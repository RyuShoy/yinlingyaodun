using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net.Http;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Text.Json;
using System.Collections.Generic;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace YinlingYaodun
{
    /// <summary>
    /// 银龄药盾 桌面客户端
    ///
    /// 一个真正的 Windows 桌面程序：
    ///   - 原生窗口（有自己的图标、标题、任务栏条目）
    ///   - 用 WebView2 内嵌界面引擎承载前端（不是浏览器套壳，窗口里没有地址栏/标签页）
    ///   - 启动时自动拉起本地后端服务，退出时自动关闭
    /// </summary>
    internal sealed class MainForm : Form
    {
        private const string BaseUrl = "http://127.0.0.1:8000";
        private const int WindowWidth = 1080;
        private const int WindowHeight = 950;

        private readonly string _root;          // 项目根目录（含 backend / frontend）
        private WebView2 _web;
        private Label _status;
        private Process _server;
        private bool _weStartedServer;
        private readonly NotifyIcon _tray = new NotifyIcon();
        private readonly System.Windows.Forms.Timer _clock = new System.Windows.Forms.Timer { Interval = 15000 };
        private HashSet<string> _pending = new HashSet<string>();
        private bool _checking;

        private void RestoreWindow()
        {
            Show();
            WindowState = FormWindowState.Normal;
            Activate();
        }

        private async Task CheckReminders()
        {
            if (_checking || IsDisposed) return;
            _checking = true;
            try
            {
                // 只轮询此窗口登录账号的提醒。游客模式不发起个人数据请求。
                var cookies = _web.CoreWebView2.CookieManager;
                var url = BaseUrl + "/api/reminders";
                var session = (await cookies.GetCookiesAsync(url)).FirstOrDefault(c => c.Name == "yl_session");
                if (session == null) { _pending.Clear(); return; }
                using var req = new HttpRequestMessage(HttpMethod.Get, url);
                req.Headers.Add("Cookie", "yl_session=" + session.Value);
                req.Headers.Add("X-Yinling","ui");
                using var resp = await Http.SendAsync(req);
                if (resp.StatusCode == System.Net.HttpStatusCode.Unauthorized)
                {
                    _pending.Clear();
                    return;
                }
                resp.EnsureSuccessStatusCode();
                using var doc = JsonDocument.Parse(await resp.Content.ReadAsStringAsync());
                var pending = new HashSet<string>();
                foreach (var item in doc.RootElement.GetProperty("events").EnumerateArray())
                    pending.Add(item.GetProperty("id").GetString());
                if (!IsDisposed && !pending.IsSubsetOf(_pending) && !ContainsFocus &&
                    (await cookies.GetCookiesAsync(url)).Any(c => c.Name == "yl_session" && c.Value == session.Value) &&
                    !IsDisposed)
                    _tray.ShowBalloonTip(10000, "银龄药盾", "有用药记录待核对，请打开应用确认。", ToolTipIcon.Info);
                _pending = pending;
            }
            catch (Exception ex) { Log("提醒检查失败 " + ex.GetType().Name); }
            finally { _checking = false; }
        }


        /// <summary>启动日志：写在程序目录 logs\app.log，便于排查启动问题</summary>
        private static void Log(string msg)
        {
            try
            {
                string dir = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "logs");
                Directory.CreateDirectory(dir);
                File.AppendAllText(Path.Combine(dir, "app.log"),
                    "[" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "] " + msg + Environment.NewLine);
            }
            catch { }
        }

        public MainForm()
        {
            _root = LocateRoot();

            Text = "银龄药盾";
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(WindowWidth, WindowHeight);
            MinimumSize = new Size(480, 640);
            BackColor = Color.FromArgb(250, 247, 242);
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

            _status = new Label
            {
                Dock = DockStyle.Fill,
                TextAlign = ContentAlignment.MiddleCenter,
                Font = new Font("Microsoft YaHei UI", 14F),
                ForeColor = Color.FromArgb(16, 101, 85),
                Text = "银龄药盾 正在启动，请稍候……",
            };
            Controls.Add(_status);

            Load += async (s, e) => await StartAsync();
            FormClosing += OnClosing;
        }

        /// <summary>定位项目根目录：支持 exe 放在根目录或 app/ 子目录</summary>
        private static string LocateRoot()
        {
            string dir = AppDomain.CurrentDomain.BaseDirectory;
            if (File.Exists(Path.Combine(dir, "backend", "main.py"))) return dir;
            string parent = Path.GetFullPath(Path.Combine(dir, ".."));
            if (File.Exists(Path.Combine(parent, "backend", "main.py"))) return parent;
            return dir;
        }

        private string PythonPath => Path.Combine(_root, "backend", ".venv", "Scripts", "python.exe");
        private string BackendMain => Path.Combine(_root, "backend", "main.py");

        private async Task StartAsync()
        {
            Log("==== 启动 ====");
            Log("程序目录: " + AppDomain.CurrentDomain.BaseDirectory);
            Log("项目根目录: " + _root);
            try
            {
                if (!File.Exists(PythonPath))
                {
                    Log("错误: 找不到 " + PythonPath);
                    if (StartSetupInstaller())
                    {
                        // 已拉起一键安装脚本，本进程退出，装完让用户重新双击
                        Close();
                        return;
                    }
                    Fail("找不到运行环境（Python 依赖）。\n\n" +
                         "首次运行需要先安装依赖，约 5–15 分钟（需联网）。\n" +
                         "包内自带 Python，无需另行安装。\n\n" +
                         "请双击本目录下的：\n" +
                         "    一键安装依赖.bat\n\n" +
                         "安装完成后，重新双击 银龄药盾.exe 即可。\n" +
                         "详细步骤见包内《运行说明.md》。");
                    return;
                }
                if (!File.Exists(BackendMain))
                {
                    Log("错误: 找不到 " + BackendMain);
                    Fail("找不到后端入口：\n" + BackendMain);
                    return;
                }

                if (!await IsServerReadyAsync())
                {
                    Log("后端未运行，正在启动: " + PythonPath);
                    StartServer();
                    SetStatus("正在加载药品知识库……");
                    if (!await WaitServerReadyAsync(120))
                    {
                        Log("错误: 后端 120 秒内未就绪");
                        Fail("后端服务在 120 秒内未能启动。\n\n请手动运行 backend\\main.py 查看报错信息。");
                        return;
                    }
                    Log("后端已就绪");
                }
                else
                {
                    Log("后端已在运行，跳过启动");
                }

                SetStatus("正在打开界面……");
                await InitWebViewAsync();
                Log("界面已打开");
            }
            catch (Exception ex)
            {
                Log("异常: " + ex);
                Fail("启动失败：\n" + ex.Message);
            }
        }

        /// <summary>
        /// 启动后端服务。
        ///
        /// ⚠️ 关键：重定向了 stdout/stderr 就**必须持续读取**，否则子进程写满管道缓冲区后
        /// 会永久阻塞——uvicorn 在事件循环里写日志，一阻塞整个服务就冻死
        /// （表现为端口可连、但任何 HTTP 请求都无响应）。
        /// 所以这里挂上 OutputDataReceived / ErrorDataReceived 并调用 BeginXxxReadLine 排空。
        /// </summary>
        private void StartServer()
        {
            var psi = new ProcessStartInfo
            {
                FileName = PythonPath,
                Arguments = "\"" + BackendMain + "\"",
                WorkingDirectory = Path.Combine(_root, "backend"),
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                StandardOutputEncoding = System.Text.Encoding.UTF8,
                StandardErrorEncoding = System.Text.Encoding.UTF8,
            };
            _server = new Process { StartInfo = psi };
            _server.OutputDataReceived += (s, e) => AppendBackendLog("out", e.Data);
            _server.ErrorDataReceived += (s, e) => AppendBackendLog("err", e.Data);
            _server.Start();
            _server.BeginOutputReadLine();
            _server.BeginErrorReadLine();
            _weStartedServer = true;
        }

        private static long _backendLogBytes;

        /// <summary>把后端输出写入 app\logs\backend.log（超过 5 MB 后只排空管道、不再写盘）</summary>
        private static void AppendBackendLog(string tag, string line)
        {
            if (line == null) return;
            if (_backendLogBytes > 5L * 1024 * 1024) return;
            try
            {
                string dir = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "logs");
                Directory.CreateDirectory(dir);
                string text = "[" + DateTime.Now.ToString("HH:mm:ss") + "][" + tag + "] "
                              + line + Environment.NewLine;
                _backendLogBytes += System.Text.Encoding.UTF8.GetByteCount(text);
                File.AppendAllText(Path.Combine(dir, "backend.log"), text,
                                   System.Text.Encoding.UTF8);
            }
            catch { }
        }

        private static readonly HttpClient Http = new HttpClient(new HttpClientHandler { UseCookies = false, AllowAutoRedirect = false }) { Timeout = TimeSpan.FromSeconds(3) };

        private static async Task<bool> IsServerReadyAsync()
        {
            try
            {
                using (var resp = await Http.GetAsync(BaseUrl + "/api/health"))
                    return resp.IsSuccessStatusCode && (await resp.Content.ReadAsStringAsync()).Contains("2.1.0");
            }
            catch { return false; }
        }

        private async Task<bool> WaitServerReadyAsync(int seconds)
        {
            for (int i = 0; i < seconds; i++)
            {
                if (_server != null && _server.HasExited) return false;
                if (await IsServerReadyAsync()) return true;
                await Task.Delay(1000);
            }
            return false;
        }

        private async Task InitWebViewAsync()
        {
            string dataDir = PickWebViewDataDir();
            if (dataDir == null)
            {
                Log("错误: 无可写数据目录");
                Fail("找不到可写入的数据目录。\n\n已尝试：\n" +
                     "  " + Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "银龄药盾") + "\n" +
                     "  " + Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "WebView2") + "\n" +
                     "  " + Path.Combine(Path.GetTempPath(), "银龄药盾-WebView2"));
                return;
            }

            var env = await CoreWebView2Environment.CreateAsync(null, dataDir, null);
            Log("WebView2 数据目录: " + dataDir);

            _web = new WebView2 { Dock = DockStyle.Fill, DefaultBackgroundColor = Color.FromArgb(250, 247, 242) };
            Controls.Remove(_status);
            Controls.Add(_web);
            _web.BringToFront();

            await _web.EnsureCoreWebView2Async(env);

            // 去掉"网页痕迹"，让它更像原生软件
            _web.CoreWebView2.Settings.AreDefaultContextMenusEnabled = false;
            _web.CoreWebView2.Settings.IsStatusBarEnabled = false;
            _web.CoreWebView2.Settings.AreDevToolsEnabled = false;

            // 每次打开桌面程序先显示游客首页，不恢复上次用户的会话。
            _web.CoreWebView2.CookieManager.DeleteCookies("yl_session", BaseUrl + "/api/");
            _web.CoreWebView2.Navigate(BaseUrl);
            _tray.Icon = Icon;
            _tray.Text = "银龄药盾 · 双击打开";
            _tray.DoubleClick += (s,e) => RestoreWindow();
            _tray.BalloonTipClicked += (s,e) => RestoreWindow();
            _tray.ContextMenuStrip = new ContextMenuStrip();
            _tray.ContextMenuStrip.Items.Add("打开银龄药盾", null, (s,e) => RestoreWindow());
            _tray.ContextMenuStrip.Items.Add("退出并停止提醒", null, (s,e) => Close());
            _tray.Visible = true;
            _clock.Tick += async (s,e) => await CheckReminders();
            _clock.Start();
            await CheckReminders();
        }

        /// <summary>
        /// 依次尝试多个数据目录，返回第一个真正可写的。
        /// 首选用户目录，其次程序自带目录（便携模式），最后临时目录。
        /// </summary>
        private static string PickWebViewDataDir()
        {
            var candidates = new System.Collections.Generic.List<string>();

            string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            if (!string.IsNullOrEmpty(local))
                candidates.Add(Path.Combine(local, "银龄药盾", "WebView2"));

            candidates.Add(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "WebView2"));

            string temp = Path.GetTempPath();
            if (!string.IsNullOrEmpty(temp))
                candidates.Add(Path.Combine(temp, "银龄药盾-WebView2"));

            foreach (string c in candidates)
            {
                try
                {
                    Directory.CreateDirectory(c);
                    string probe = Path.Combine(c, ".write_probe");
                    File.WriteAllText(probe, "ok");
                    File.Delete(probe);
                    return c;
                }
                catch { }
            }
            return null;
        }

        private void SetStatus(string text)
        {
            if (_status != null) _status.Text = text;
        }

        private void Fail(string message)
        {
            MessageBox.Show(this, message, "银龄药盾", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }

        /// <summary>
        /// 缺少 Python 运行环境时，询问并拉起根目录的「一键安装依赖.bat」。
        ///
        /// 依赖体积约 200–400 MB（sentence-transformers 会带 torch），无法放进交付包，
        /// 所以首次运行必须装一次；这里把"死路"变成"点一下就装"。
        /// 返回 true 表示已发起安装，调用方应退出程序。
        /// </summary>
        private bool StartSetupInstaller()
        {
            string bat = Path.Combine(_root, "一键安装依赖.bat");
            if (!File.Exists(bat))
            {
                Log("未找到一键安装脚本: " + bat);
                return false;
            }

            var answer = MessageBox.Show(this,
                "首次运行需要先安装运行环境（Python 依赖）。\n\n" +
                "· 使用包内自带的 Python，无需另行安装 Python\n" +
                "· 需要联网下载依赖，约 5–15 分钟（取决于网速）\n\n" +
                "是否现在自动安装？\n" +
                "安装完成后，请重新双击 银龄药盾.exe。",
                "银龄药盾 · 首次运行",
                MessageBoxButtons.YesNo, MessageBoxIcon.Information);
            if (answer != DialogResult.Yes) return false;

            try
            {
                // /k 保留控制台窗口，便于用户看到安装进度与报错
                Process.Start(new ProcessStartInfo
                {
                    FileName = "cmd.exe",
                    Arguments = "/k \"" + bat + "\"",
                    WorkingDirectory = _root,
                    UseShellExecute = true
                });
                Log("已启动一键安装脚本: " + bat);
                return true;
            }
            catch (Exception ex)
            {
                Log("启动安装脚本失败: " + ex.Message);
                return false;
            }
        }

        private void OnClosing(object sender, FormClosingEventArgs e)
        {
            _clock.Stop();
            _clock.Dispose();
            _tray.Dispose();
            try
            {
                if (_web != null) { _web.Dispose(); _web = null; }
            }
            catch { }

            // 只关闭"本程序启动的"后端，避免误杀用户自己开的服务
            if (_weStartedServer && _server != null && !_server.HasExited)
            {
                try
                {
                    _server.Kill();
                    _server.WaitForExit(5000);
                }
                catch { }
            }
        }
    }

    internal static class Program
    {
        [STAThread]
        private static void Main()
        {
            bool createdNew;
            using (var mutex = new Mutex(true, "YinlingYaodun_SingleInstance_v1", out createdNew))
            {
                if (!createdNew)
                {
                    MessageBox.Show("银龄药盾已经在运行了。", "银龄药盾",
                        MessageBoxButtons.OK, MessageBoxIcon.Information);
                    return;
                }

                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.Run(new MainForm());
            }
        }
    }
}
