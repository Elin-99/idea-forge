#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Idea Forge 交付物校验器

把 SKILL.md 里可机检的规则变成可执行检查。用途：
  1. 交付前 AI 自查（跑一遍，红了就地修）
  2. 回归测试：改 SKILL.md 后跑历史样本，确认没退化

用法：
  python scripts/validate_delivery.py <文件路径> [--type snapshot|checklist|artifact|auto]
  python scripts/validate_delivery.py samples/            # 批量校验目录

退出码：0 = 全部通过；1 = 有 FAIL。
只输出结果，不修改文件。
"""

import argparse
import os
import re
import sys

# ---------- 通用规则 ----------

# 快照必填字段（缺失即 FAIL）
SNAPSHOT_FIELDS = [
    "一句话目的", "产物类型", "主线", "已定决策", "待定",
    "明确不做", "关键约束与边界", "完成标志", "停车场", "下一步", "开放入口",
]

# 步骤明细必填字段
STEP_FIELDS = ["目的", "输入", "动作", "产出", "验收", "边界", "依赖", "状态"]

# 不可移植词：出现即 FAIL（换 AI 会断线）
NON_PORTABLE = ["参照上文", "按之前说的", "按前面说的", "如前所述", "上文说过", "同上所述"]

# 空泛验收词：出现在「验收」字段即 FAIL
VAGUE_ACCEPT = ["做好了", "质量达标", "效果不错", "差不多", "完成了就行", "质量好"]

# 阶段型动词标题（只出现在步骤标题里即 WARN）
STAGE_VERBS = ["搭建", "搭框架", "做优化", "完善", "优化", "建设", "推进"]


class Result:
    def __init__(self):
        self.items = []

    def add(self, level, code, msg):
        self.items.append((level, code, msg))

    def fail(self, code, msg):
        self.add("FAIL", code, msg)

    def warn(self, code, msg):
        self.add("WARN", code, msg)

    def ok(self, code, msg):
        self.add("OK", code, msg)

    @property
    def failed(self):
        return [i for i in self.items if i[0] == "FAIL"]

    @property
    def warned(self):
        return [i for i in self.items if i[0] == "WARN"]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


# ---------- 快照校验 ----------

def check_snapshot(text, res):
    # 必填字段
    for field in SNAPSHOT_FIELDS:
        if re.search(r"^#{1,4}\s*" + re.escape(field), text, re.M):
            res.ok("SNAP-FIELD", f"字段存在：{field}")
        else:
            res.fail("SNAP-FIELD", f"缺字段：{field}")

    # 决定性问题数量（决定性小节下的编号列表项）
    m = re.search(r"###\s*决定性.*?\n(.*?)(?=\n###|\n##|\Z)", text, re.S)
    if m:
        items = re.findall(r"^\s*(?:\d+[.、)]|[-*])\s+\S", m.group(1), re.M)
        n = len(items)
        if n > 3:
            res.fail("SNAP-DECISIVE", f"决定性问题 {n} 个 > 3，答了才能往下走")
        elif n == 0:
            res.warn("SNAP-DECISIVE", "决定性小节为空")
        else:
            res.ok("SNAP-DECISIVE", f"决定性问题 {n} 个（≤3）")

    # 完成标志非空
    m = re.search(r"##\s*完成标志\s*\n+(.*?)(?=\n##|\Z)", text, re.S)
    if m:
        body = m.group(1).strip()
        if not body or body.startswith("<") or body.startswith("（") :
            res.fail("SNAP-DONE", "完成标志为空或仍是占位符")
        elif re.search(r"[。.!?？]", body):
            res.ok("SNAP-DONE", "完成标志可观察")
        else:
            res.warn("SNAP-DONE", "完成标志不像可观察的描述")

    # 版本与状态
    if re.search(r"版本：\s*v\d+", text):
        res.ok("SNAP-VER", "有版本号")
    else:
        res.fail("SNAP-VER", "缺版本号（版本：v<n>）")

    # 可移植性
    hits = [w for w in NON_PORTABLE if w in text]
    if hits:
        res.fail("SNAP-PORT", f"出现不可移植表述：{hits}（换 AI 会断线）")
    else:
        res.ok("SNAP-PORT", "无可移植性问题")

    # 残留个人画像用语（公开版不应硬编码某个人的习惯）
    personal = ["语音转文字", "我的个人", "本人偏好"]
    ph = [w for w in personal if w in text]
    if ph:
        res.warn("SNAP-PERSONAL", f"疑似个人画像硬编码：{ph}，应移到个性化文件")

    return res


# ---------- 步骤清单校验 ----------

def check_checklist(text, res):
    # 五段结构
    for section in ["一、总览", "二、步骤明细", "三、变更记录", "四、开放想法", "五、给 AI 的执行约定"]:
        if re.search(r"^#{1,3}\s*" + re.escape(section), text, re.M):
            res.ok("CL-STRUCT", f"段落存在：{section}")
        else:
            res.fail("CL-STRUCT", f"缺段落：{section}")

    # 步骤明细抽取
    detail = re.search(r"##\s*二、步骤明细\s*\n(.*?)(?=\n##\s*三、)", text, re.S)
    if not detail:
        res.fail("CL-DETAIL", "找不到「二、步骤明细」正文")
        return res
    body = detail.group(1)

    steps = re.split(r"^###\s+", body, flags=re.M)[1:]
    steps = [s for s in steps if s.strip()]
    n = len(steps)

    # 步骤数 5~12
    if n < 5:
        res.fail("CL-COUNT", f"步骤数 {n} < 5，可能有一步含多个产出")
    elif n > 12:
        res.fail("CL-COUNT", f"步骤数 {n} > 12，范围未收敛")
    else:
        res.ok("CL-COUNT", f"步骤数 {n}（5~12）")

    ids = []
    for step in steps:
        head = step.split("\n", 1)[0].strip()
        m = re.match(r"(S\d+(?:\.\d+)*)", head)
        if not m:
            res.fail("CL-ID", f"步骤标题缺少合法 ID：{head[:30]}")
            continue
        sid = m.group(1)
        ids.append(sid)
        title = head[len(sid):].lstrip(" ·-—.")

        # 标题动词开头 + 长度
        if not title:
            res.fail("CL-TITLE", f"{sid} 缺标题")
        elif len(title) < 6 or len(title) > 20:
            res.warn("CL-TITLE", f"{sid} 标题长度 {len(title)}，建议 6~14 字")
        for v in STAGE_VERBS:
            if title.startswith(v):
                res.warn("CL-TITLE", f"{sid} 标题「{title}」像阶段而非可验收产出")

        # 八字段
        for field in STEP_FIELDS:
            if re.search(r"[-*]\s*\*\*" + re.escape(field) + r"\*\*\s*[:：]", step):
                res.ok("CL-FIELD", f"{sid} 有 {field}")
            else:
                res.fail("CL-FIELD", f"{sid} 缺字段：{field}")

        # 验收不可空泛
        m_acc = re.search(r"[-*]\s*\*\*验收\*\*\s*[:：][ \t]*(.*)", step)
        if m_acc:
            acc = m_acc.group(1).strip()
            bad = [w for w in VAGUE_ACCEPT if w in acc]
            if bad:
                res.fail("CL-ACCEPT", f"{sid} 验收空泛：{bad}")
            elif acc.startswith("<"):
                res.fail("CL-ACCEPT", f"{sid} 验收仍是占位符")
            else:
                res.ok("CL-ACCEPT", f"{sid} 验收可判定")

        # 边界至少一条
        m_bd = re.search(r"[-*]\s*\*\*边界\*\*\s*[:：][ \t]*(.*)", step)
        if m_bd:
            bd = m_bd.group(1).strip()
            if not bd or bd.startswith("<"):
                res.fail("CL-BOUND", f"{sid} 边界为空")
            else:
                res.ok("CL-BOUND", f"{sid} 有边界")

        # 动作条数 3~5
        m_act = re.search(r"[-*]\s*\*\*动作\*\*\s*[:：][ \t]*\n(.*?)(?=\n[-*]\s*\*\*|\Z)", step, re.S)
        if m_act:
            cnt = len(re.findall(r"^\s*(?:\d+[.、)]|[-*])\s+\S", m_act.group(1), re.M))
            if cnt < 3:
                res.warn("CL-ACT", f"{sid} 动作只有 {cnt} 条，建议 3~5 条")
            elif cnt > 5:
                res.warn("CL-ACT", f"{sid} 动作 {cnt} 条 > 5，建议拆步")
            else:
                res.ok("CL-ACT", f"{sid} 动作 {cnt} 条")

    # ID 唯一
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        res.fail("CL-ID", f"步骤 ID 重复：{sorted(dup)}")
    elif ids:
        res.ok("CL-ID", f"ID 唯一，共 {len(ids)} 个")

    # 六条执行约定
    m = re.search(r"##\s*五、给 AI 的执行约定\s*\n(.*)$", text, re.S)
    if m:
        cnt = len(re.findall(r"^\s*\d+[.、)]\s+\S", m.group(1), re.M))
        if cnt >= 6:
            res.ok("CL-CONV", f"执行约定 {cnt} 条（≥6）")
        else:
            res.fail("CL-CONV", f"执行约定只有 {cnt} 条，应为 6 条")
    else:
        res.fail("CL-CONV", "缺「五、给 AI 的执行约定」")

    # 变更记录表
    m = re.search(r"##\s*三、变更记录\s*\n(.*?)(?=\n##)", text, re.S)
    if m and "|" in m.group(1):
        res.ok("CL-CHANGE", "有变更记录表")
    else:
        res.fail("CL-CHANGE", "变更记录缺表格")

    # 可移植性
    hits = [w for w in NON_PORTABLE if w in body]
    if hits:
        res.fail("CL-PORT", f"步骤明细出现不可移植表述：{hits}")
    else:
        res.ok("CL-PORT", "步骤明细自含")

    return res


# ---------- 产物校验 ----------

def check_artifact(text, res):
    required = ["角色", "背景", "目标", "范围", "输入材料", "输出要求", "规则与约束", "验收标准", "执行方式"]
    for field in required:
        if re.search(r"^#{1,3}\s*" + re.escape(field), text, re.M):
            res.ok("AR-STRUCT", f"含章节：{field}")
        else:
            res.fail("AR-STRUCT", f"缺章节：{field}")

    if re.search(r"待补充|待定|TODO|TBD", text):
        res.fail("AR-PLACEHOLDER", "存在空洞占位符（待补充/TODO）")
    else:
        res.ok("AR-PLACEHOLDER", "无空洞占位符")

    return res


# ---------- 调度 ----------

def detect_type(text):
    if re.search(r"^#\s*需求快照", text, re.M):
        return "snapshot"
    if re.search(r"^#\s*执行步骤清单", text, re.M):
        return "checklist"
    if re.search(r"^#\s*角色", text, re.M):
        return "artifact"
    return "auto"


def validate_file(path, forced=None):
    text = read(path)
    res = Result()
    t = forced or detect_type(text)
    if t == "snapshot":
        check_snapshot(text, res)
    elif t == "checklist":
        check_checklist(text, res)
    elif t == "artifact":
        check_artifact(text, res)
    else:
        res.fail("TYPE", "无法识别文件类型")
    return res, t


def print_report(path, res, t):
    print(f"\n=== {path}  [{t}] ===")
    for level, code, msg in res.items:
        if level == "FAIL":
            print(f"  [FAIL] {code}: {msg}")
    if res.warned:
        for level, code, msg in res.warned:
            print(f"  [WARN] {code}: {msg}")
    ok_n = len([i for i in res.items if i[0] == "OK"])
    print(f"  汇总: {ok_n} 通过 / {len(res.warned)} 警告 / {len(res.failed)} 失败")
    return len(res.failed)


def main():
    ap = argparse.ArgumentParser(description="Idea Forge 交付物校验器")
    ap.add_argument("target", help="文件路径或目录")
    ap.add_argument("--type", choices=["snapshot", "checklist", "artifact", "auto"], default="auto")
    args = ap.parse_args()

    files = []
    if os.path.isdir(args.target):
        for root, _, names in os.walk(args.target):
            for n in sorted(names):
                if n.endswith(".md"):
                    files.append(os.path.join(root, n))
    else:
        files.append(args.target)

    if not files:
        print("没有找到可校验的文件", file=sys.stderr)
        return 1

    total_fail = 0
    for f in files:
        try:
            res, t = validate_file(f, None if args.type == "auto" else args.type)
        except Exception as e:  # noqa: BLE001
            print(f"\n=== {f} ===\n  [FAIL] READ: {e}")
            total_fail += 1
            continue
        total_fail += print_report(f, res, t)

    print("\n" + "=" * 50)
    if total_fail:
        print(f"校验未通过：共 {total_fail} 个文件存在 FAIL")
        return 1
    print("校验通过：全部文件无 FAIL")
    return 0


if __name__ == "__main__":
    sys.exit(main())
