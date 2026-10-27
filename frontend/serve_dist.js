/**
 * 银龄药盾 - 前端静态托管服务器（零依赖，替代 Vite）
 *
 * 用途：这台机器无法运行未签名的 esbuild.exe，Vite dev server 起不来。
 *      本脚本直接托管 frontend/dist 预构建产物，并把 /api 反代到后端 8000，
 *      从而绕开 esbuild，让网页端在 5174 端口可用。
 *
 * 启动：node frontend/serve_dist.js
 * 访问：http://127.0.0.1:5174
 *
 * 注意：修改 frontend/src 下的源码不会生效（需重新构建），这里只托管已有产物。
 */

const http = require('http')
const fs = require('fs')
const path = require('path')

const DIST = path.join(__dirname, 'dist')
const PORT = Number(process.env.PORT || 5174)
const HOST = process.env.HOST || '127.0.0.1'
const API_TARGET = { host: '127.0.0.1', port: Number(process.env.API_PORT || 8000) }

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.ico': 'image/x-icon',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.map': 'application/json; charset=utf-8',
}

function send(res, code, body, headers) {
  res.writeHead(code, Object.assign({ 'Cache-Control': 'no-cache' }, headers || {}))
  res.end(body)
}

/** 把 /api/* 原样转发到后端，返回后端响应 */
function proxy(req, res) {
  const opts = {
    host: API_TARGET.host,
    port: API_TARGET.port,
    method: req.method,
    path: req.url,
    headers: Object.assign({}, req.headers, { host: `${API_TARGET.host}:${API_TARGET.port}` }),
  }
  const up = http.request(opts, (upRes) => {
    res.writeHead(upRes.statusCode, upRes.headers)
    upRes.pipe(res)
  })
  up.on('error', (err) => {
    console.error(`[代理失败] ${req.method} ${req.url} -> ${err.message}`)
    send(res, 502, JSON.stringify({ detail: `后端未就绪或已停止：${err.message}` }), {
      'Content-Type': 'application/json; charset=utf-8',
    })
  })
  req.pipe(up)
}

/** 静态文件；找不到且非资源请求时回退到 index.html（支持前端路由刷新） */
function serveStatic(req, res) {
  let urlPath
  try {
    urlPath = decodeURIComponent(new URL(req.url, 'http://localhost').pathname)
  } catch {
    return send(res, 400, 'Bad Request', { 'Content-Type': 'text/plain; charset=utf-8' })
  }

  let filePath = path.join(DIST, urlPath)
  // 防目录穿越
  if (!filePath.startsWith(DIST)) {
    return send(res, 403, 'Forbidden', { 'Content-Type': 'text/plain; charset=utf-8' })
  }

  fs.stat(filePath, (err, stat) => {
    if (err || stat.isDirectory()) {
      if (path.extname(urlPath)) {
        return send(res, 404, 'Not Found', { 'Content-Type': 'text/plain; charset=utf-8' })
      }
      filePath = path.join(DIST, 'index.html')
    }
    fs.readFile(filePath, (e2, data) => {
      if (e2) return send(res, 404, 'Not Found', { 'Content-Type': 'text/plain; charset=utf-8' })
      const ext = path.extname(filePath).toLowerCase()
      send(res, 200, data, { 'Content-Type': MIME[ext] || 'application/octet-stream' })
    })
  })
}

if (!fs.existsSync(path.join(DIST, 'index.html'))) {
  console.error(`[错误] 未找到 ${DIST}\\index.html，请先在 frontend 目录执行 npm run build`)
  process.exit(1)
}

http
  .createServer((req, res) => {
    if (req.url.startsWith('/api/') || req.url === '/api') return proxy(req, res)
    serveStatic(req, res)
  })
  .listen(PORT, HOST, () => {
    console.log('='.repeat(58))
    console.log('  银龄药盾 - 前端静态托管服务器（Vite 替代方案）')
    console.log('='.repeat(58))
    console.log(`  网页端:  http://${HOST}:${PORT}`)
    console.log(`  API反代: /api/* -> http://${API_TARGET.host}:${API_TARGET.port}`)
    console.log(`  产物目录: ${DIST}`)
    console.log('  停止服务: Ctrl+C')
    console.log('='.repeat(58))
  })
