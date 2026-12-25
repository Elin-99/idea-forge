# 贡献指南

## 改 SKILL.md 的规矩

**SKILL.md 是主流程，永远保持精简。** 详细规范放 `references/`，AI 按需加载。

判断标准：SKILL.md 正文控制在 **8000 字以内**。超了就是把该拆的东西塞进来了。

改动后必须做两件事：

```bash
# 1. 跑回归，确认示例没退化
python scripts/validate_delivery.py samples/

# 2. 检查 frontmatter 与文件引用
python -c "
import re
s=open('SKILL.md',encoding='utf-8').read()
fm=re.match(r'---\n(.*?)\n---\n',s,re.S).group(1)
d=re.search(r'description:\s*(.*)',fm,re.S).group(1).strip()
print('description 长度:',len(d))
print('正文长度:', len(s.split('---',2)[2]))
"
```

## 加新规则

| 要加的东西 | 放哪 |
|-------------|------|
| 新的执行步骤、硬性约束 | `SKILL.md` |
| 详细的字段规范、常见毛病 | `references/` |
| 新的提问角度、视角族 | `references/lens-library.md` |
| 新产物类型的配方 | `references/artifact-recipes.md` |
| 可复制的空白模板 | `assets/` |
| 测试点子 | `tests/test-cases.md` |
| 完整示例 | `samples/` |

## 加新产品类型

1. 在 `references/artifact-recipes.md` 加配方，写明必含字段
2. 在 `SKILL.md` 的「交付」一节补上必含字段清单
3. 在 `scripts/validate_delivery.py` 的 `check_artifact` 加结构检查
4. 在 `samples/` 加一个通过校验的样例

## 加新校验规则

规则必须是**机械可判定**的 —— 能用正则或字符串匹配判定的才写进 `validate_delivery.py`。

「写得好一点」这种不能写；「验收字段不得包含『质量达标』」可以写。

新增规则同时更新 `tests/test-cases.md` 的验收标准。

## 不要做的事

- 不要把某个具体用户的习惯写进 `SKILL.md` 或 `references/default-preferences.md`。个性化放 `references/user-profile.local.md`（模板在 `assets/user-profile.template.md`）。
- 不要在 `references/default-preferences.md` 里硬编码个人的输入习惯（如语音输入）到「默认值」段落；这类放到「已知可加项」。
- 不要为了显得全面而加规则。每条规则都该能说清「它防住了什么失败」。
- 不要改 `samples/` 里示例的字段结构来迁就校验器的 bug —— 是校验器该改。

## 提交前

- [ ] `python scripts/validate_delivery.py samples/` 全绿
- [ ] SKILL.md 正文 ≤ 8000 字
- [ ] 新增的文件引用在 SKILL.md「文件指引」表里登记
- [ ] description 仍然说清了「什么时候该用它」
- [ ] 没夹带个人信息
