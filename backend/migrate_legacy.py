"""供原设备数据管理人离线核实旧档案归属。无网络接口，不读取命令行密码。"""
from getpass import getpass
from core import accounts
from core import schedule_db as db
from core.config import settings


def unassigned():
    with db.connection() as conn:
        return conn.execute("""SELECT u.user_id, u.name, u.created_at, count(p.id) AS plans
            FROM users u LEFT JOIN plans p ON p.user_id=u.user_id AND p.active=1
            WHERE u.account_id IS NULL GROUP BY u.user_id ORDER BY u.created_at""").fetchall()


def attach(aid, uid):
    # 仅允许一次性绑定原来无主的记录，绝不改变已绑定的归属。
    with db.connection(True) as conn:
        if not conn.execute("UPDATE users SET account_id=? WHERE user_id=? AND account_id IS NULL",
                            (aid, uid)).rowcount:
            raise ValueError("该档案已分配或不存在")
        conn.execute("UPDATE accounts SET current_uid=? WHERE account_id=?", (uid, aid))


def main():
    print("请先关闭银龄药盾并备份数据库。仅限本机数据管理人经本人同意后操作。")
    if not settings.DB_PATH.is_file():
        return print("本机没有旧数据库。")
    db.init_db()
    username = input("接收档案的已注册账号（直接回车取消） ").strip()
    if not username:
        return
    aid = accounts.authenticate(username, getpass("请输入该账号的密码 "))
    if not aid:
        return print("账号或密码不正确。")
    rows = unassigned()
    if not rows:
        return print("没有未分配的旧档案。")
    for i, row in enumerate(rows, 1):
        print(f"{i}. {row['name']} · 建档于 {row['created_at']} · 启用计划 {row['plans']} 条")
    choice = input("请核对身份并选择要绑定的档案序号（直接回车取消） ").strip()
    if not choice.isdecimal() or not 1 <= int(choice) <= len(rows):
        return print("已取消。")
    row = rows[int(choice)-1]
    print(f"即将把「{row['name']}」的全部原记录绑定到「{username}」并设为当前档案。")
    if input("已取得授权并核实归属，请输入 确认绑定 继续 ").strip() != "确认绑定":
        return print("已取消。")
    attach(aid, row["user_id"])
    print("已绑定。请登录后在「我的 → 今日用药」逐条核对提醒。")


if __name__ == "__main__":
    main()
