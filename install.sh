#!/usr/bin/env bash
# spec-sonar → ~/.claude/skills 安裝器（canonical 留在本 repo，安裝的是副本）
#
# 為什麼需要這支（2026-07-26 建立）：
#   三支 skill 裡有兩支的 references/ 已在 repo 內自帶，可以直接遞迴複製；
#   但 audit-existing-project 例外 —— 它的兩個 reference 檔在 repo 裡**不在 skill 資料夾內**：
#       modes/audit-mode.md      → references/audit-mode.md
#       tools/project-scanner.py → references/project-scanner.py
#   也就是安裝時有「搬家轉換」。這正是**不能用 plain symlink** 的原因：
#   symlink 會讓 SKILL.md 裡的 `references/...` 路徑指向不存在的位置。
#   在這支腳本出現之前，這個轉換靠人手做，結果是全域副本悄悄落後正本
#   （2026-07-26 實測：全域是 7/4 的舊快照，正本已到 7/8）。
#
# 用法：  bash install.sh            # 安裝/更新全部三支
#         bash install.sh --check    # 只比對差異、不寫入（退出碼 1 = 有漂移）
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
CHECK=0
[ "${1:-}" = "--check" ] && CHECK=1

drift=0

# $1=來源檔  $2=目的檔
place() {
  local from="$1" to="$2"
  if [ ! -f "$from" ]; then echo "  ❌ 缺來源檔：$from"; drift=1; return; fi
  if [ "$CHECK" = "1" ]; then
    # 換行符正規化後再比 —— 本腳本 cp 的是 repo 工作目錄那份（可能 CRLF），
    # 而 `specmit init` 從 GitHub 抓的是 LF 原檔。逐位元組比會恆報一次假漂移，
    # 而一個永遠紅一次的漂移偵測器，等於在訓練人忽略它。
    if [ -f "$to" ] && cmp -s <(tr -d '' < "$from") <(tr -d '' < "$to"); then
      echo "  ✅ $(basename "$to")"
    else
      echo "  ⚠️  漂移/缺少：$to"; drift=1
    fi
  else
    mkdir -p "$(dirname "$to")"
    cp "$from" "$to"
    echo "  → $to"
  fi
}

echo "spec-sonar skills $([ "$CHECK" = 1 ] && echo '差異檢查' || echo '安裝') → $DEST"

for name in audit-existing-project goal-decomposer idea-to-spec; do
  echo "[$name]"
  place "$SRC/skills/$name/SKILL.md" "$DEST/$name/SKILL.md"
  # 自帶的 references/（goal-decomposer / idea-to-spec）
  if [ -d "$SRC/skills/$name/references" ]; then
    for f in "$SRC/skills/$name/references/"*; do
      [ -e "$f" ] || continue
      place "$f" "$DEST/$name/references/$(basename "$f")"
    done
  fi
done

# ── 特例：audit-existing-project 的 references 來自 repo 其他目錄（安裝時搬家）──
echo "[audit-existing-project · 轉換件]"
place "$SRC/modes/audit-mode.md"      "$DEST/audit-existing-project/references/audit-mode.md"
place "$SRC/tools/project-scanner.py" "$DEST/audit-existing-project/references/project-scanner.py"

if [ "$CHECK" = "1" ]; then
  [ "$drift" = "0" ] && echo "✅ 全部與正本一致" || echo "⚠️ 有漂移 —— 跑 \`bash install.sh\` 重新安裝"
  exit "$drift"
fi
echo "✅ 完成。這三支 skill 現在會在 Claude Code 自動觸發。"
echo "   之後正本有更動 → 重跑本腳本；想先看差異 → bash install.sh --check"
