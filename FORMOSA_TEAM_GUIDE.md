# FORMOSA 專題團隊開發手冊

**CA2026 Term Project · 三人協作規範**
版本：v1.2（2026-12-10）｜適用於團隊內部開發、測試及上游貢獻

> 本手冊補充 FORMOSA 官方 README 與 CONTRIBUTING，不取代官方規範。所有組員應先閱讀第 1–4 節；遇到 CI 失敗、分支落後或上游更新時，再查閱對應章節。分工與交付期限依團隊既有安排及課程公告，不在本手冊重新定義。

## 1. 必須遵守的團隊規則

1. 使用共同 Repository：<https://github.com/JackChang92318/formosa>。接受 Collaborator 邀請後直接 Clone，不必再各自 Fork。
2. 所有新工作分支從最新的 `develop` 建立；不得直接 Push 至 `develop`，也不得將日常工作提交至 `main`。
3. 每次 PR 只處理一個明確任務，附上測試結果、必要的實驗紀錄及已知限制。
4. 團隊內部 PR 的 Base Repository 必須是 `JackChang92318/formosa`，Base Branch 必須是 `develop`。
5. 必要 CI 通過、分支與最新 `develop` 相容後才能合併。不得跳過測試、偽造結果或修改 CI 以掩蓋錯誤。
6. PR 作者負責自己的測試失敗、Merge Conflict 及分支更新；有跨模組衝突再與相關組員協調。
7. 不得任意改動共同 Baseline、工具鏈、測試範圍及團隊規則。確有必要時，先與團隊確認並記錄原因。
8. 專題 Repository 為公開；不得提交 Token、密碼、私鑰或含敏感資料的紀錄。

## 2. Repository、分支與 Baseline

| 名稱 | 用途 |
| --- | --- |
| `upstream` | 官方 FORMOSA：`FORMOSA-GPGPU/formosa` |
| `origin` | 團隊 Fork：`JackChang92318/formosa` |
| `origin/main` | 保留給官方版本同步，不作為日常團隊開發分支 |
| `origin/develop` | 團隊預設分支、共同整合分支，受 Ruleset 保護 |
| `feature/<task>` | 功能開發分支 |
| `fix/<task>` | Bug 修正分支 |
| `docs/<task>` | 文件及開發紀錄分支 |
| `ci/<task>` | 團隊 CI 設定分支 |

團隊起始實驗 Baseline：

```text
8cfb9d9788acb808349ea19f29c368241af3bbe4
```

`develop` 會隨著團隊 PR 合併而前進；它不是永遠不變的 Baseline。效能比較時，須記錄實際使用的 baseline commit 和 experiment commit，並維持相同的測試條件。

## 3. 首次設定開發環境（WSL Ubuntu / Bash）

### 3.1 取得 Repository

先接受 GitHub Collaborator 邀請。在 WSL Ubuntu Terminal（非 Windows PowerShell）執行：

```bash
mkdir -p ~/.local/src
cd ~/.local/src
git clone -b develop https://github.com/JackChang92318/formosa.git
cd formosa
git remote add upstream https://github.com/FORMOSA-GPGPU/formosa.git
git remote -v
git branch --show-current
```

若已 Clone 或已設定 `upstream`，不要重複執行相應步驟。若從 PowerShell 開始，可先執行 `wsl -d Ubuntu`（依實際發行版名稱調整）。

### 3.2 安裝 Nix（官方 README）

尚未安裝 Nix 才執行：

```bash
curl --proto '=https' --tlsv1.2 -sSf -L https://install.determinate.systems/nix | sh -s -- install
```

按照安裝程式提示操作，必要時重新開啟 Terminal。進入專案：

```bash
cd ~/.local/src/formosa
nix develop
```

第一次可能需下載大量套件；後續可使用快取。確認工具可用：

```bash
xmake --version
clang --version
```

團隊起始驗證環境為 Xmake 3.0.4、Clang 20.1.8；實際版本應由所使用 commit 的 Nix 設定決定，不必手動替換系統編譯器。

### 3.3 選用 direnv（官方推薦）

以下為 Ubuntu / Bash 的官方 README 流程，只需設定一次。若在 `nix develop` 開啟的子 Shell，先 `exit` 返回一般 Shell。

```bash
nix profile install nixpkgs#direnv nixpkgs#nix-direnv
echo 'eval "$(direnv hook bash)"' >> ~/.bashrc
mkdir -p ~/.config/direnv
echo 'source $HOME/.nix-profile/share/nix-direnv/direnvrc' >> ~/.config/direnv/direnvrc
exec $SHELL
```

重新載入 Shell 後：

```bash
cd ~/.local/src/formosa
direnv allow
```

進入目錄自動載入 Nix 環境，離開則自動卸載。首次 `.envrc is blocked` 是授權機制；先確認檔案內容可信再執行 `direnv allow`。已設定者不要反覆追加 `.bashrc`。Docker 為官方替代方案，不是使用 Nix 的必要條件。

### 3.4 驗證建置

```bash
xmake f -m debug --workflow=simtix.pipelined_sm
xmake
xmake test
```

這是官方 CONTRIBUTING 的開發範例。成功後即可開始針對自己負責的元件開發，不必每位組員都先重跑完整 Regression。

### 3.5 啟用團隊 Git Hook

為避免建立 Pull Request 時誤選官方 FORMOSA Repository，團隊提供 `.githooks/pre-push`，在執行 `git push` 時自動顯示正確的團隊 PR 連結。

首次 Clone 後，在專案目錄執行：

```bash
git config --show-origin --get core.hooksPath
ls -la .git/hooks
```

確認沒有其他需要保留的自訂 Hook，再執行：

```bash
git config --local core.hooksPath .githooks
```

此設定只需執行一次，且只影響目前的 Repository，不會影響其他專案。

往後正常使用：

```bash
git push
```

首次上傳新分支仍須設定遠端追蹤分支，例如：

```bash
git push -u origin feature/scheduler
```

Terminal 將顯示 Team Pull Request 連結，其目標為團隊 Repository 的 develop 分支。

注意事項：

- Git Hook 隨 Repository 一起下載及更新，但每位組員仍須在首次 Clone 後手動啟用。
- Hook 只顯示連結，不會自動建立 PR，也不會阻擋 Push。
- 連結在 Push 完成前顯示，因此必須確認 Push 成功後再使用。
- 建立 PR 前仍須確認 Base Repository 為 JackChang92318/formosa，Base Branch 為 develop。
- main、develop、upstream/*、Tag、刪除分支及非團隊 Repository 的 Push 不會產生團隊 PR 連結。

## 4. 日常工作流程（每位組員）

### 4.1 開始新任務

先確認沒有未提交的工作，再從最新 `develop` 建立分支。以下以 Scheduler 為命名範例，實際分支名稱依分工決定。

```bash
git status
git switch develop
git pull --ff-only origin develop
git switch -c feature/scheduler
```

### 4.2 開發、測試、上傳

```bash
# 修改程式碼，執行適合任務的本機測試
git status
git diff
git add <實際修改的檔案>
git diff --cached
git commit -m "feat: describe the actual change"

# Local lint check before pushing
git fetch origin
pre-commit run --from-ref origin/develop --to-ref HEAD

# Push only after lint passes
git push -u origin feature/scheduler
```

`<實際修改的檔案>` 是占位符，需換成真實路徑。避免不加檢查地 `git add .`。首次 Push 使用 `-u` 設定追蹤分支，後續可直接 `git push`。開發中可多次 Commit 與 Push，不需要每次都開 PR。

每次 Push 前，應在 Nix 開發環境中執行上述 pre-commit 檢查。若檢查失敗或自動修改檔案，須檢查修改內容、重新 Commit 並再次執行檢查，確認通過後才能 Push。本機 Lint 不能取代 GitHub CI。

建議 Commit 使用簡短英文、描述具體修改，如 `feat: add per-PC instruction counters`、`test: add divergent control-flow cases`、`fix: correct lane mask accounting`。這是團隊命名建議，不是 GitHub 強制規則。

### 4.3 建立團隊 PR（準備好再送）

在團隊 GitHub Repository 建立 PR：

| 欄位 | 正確值 |
| --- | --- |
| Base repository | `JackChang92318/formosa` |
| Base branch | `develop` |
| Head repository | `JackChang92318/formosa` |
| Compare branch | 自己的工作分支，例如 `feature/scheduler` |

**重要：Fork 的 PR 建立頁有可能預設指向官方 `FORMOSA-GPGPU/formosa`，每次新建 PR 都要確認 Base Repository。** 可直接使用網址（將工作分支名稱換成自己的）：

<https://github.com/JackChang92318/formosa/compare/develop...feature/scheduler?expand=1>

上方分支名稱只是示範，不保證該分支已存在。若使用 GitHub CLI（選用，需先安裝及登入），可明確指定團隊 Repository：

```bash
gh pr create --repo JackChang92318/formosa --base develop \
  --head "$(git branch --show-current)" --web
```

送出前檢查 Files changed，確認沒有其他組員的無關修改、臨時測試文件、生成檔或秘密資訊。

啟用團隊 Git Hook 後，請優先使用 Terminal 中 Team Pull Request 所提供的連結，不要直接使用 GitHub 預設提供的 PR 連結，以避免誤將 PR 提交至官方 FORMOSA Repository。

### 4.4 PR 描述範本（英文）

```markdown
## Changes
- What changed and why.

## Validation
- Commands executed:
- Test results:
- Baseline / experiment commit (if applicable):

## Notes
- Known limitations, dependencies or follow-up work (if any).
```

### 4.5 合併與下一個任務

CI 通過且滿足所有合併條件後，可以手動合併；若 PR 提供 Enable auto-merge，可啟用，等待 GitHub 自動合併。不是每次 Push 都會自動建立 PR，Auto-merge 也不是全域自動套用至所有 PR。

確認 PR 顯示 Merged 後，再同步本機並清理已完成分支：

```bash
git switch develop
git pull --ff-only origin develop
git branch -d feature/scheduler
```

若 `-d` 因 squash/rebase 等歷史差異拒絕刪除，先確認 PR 已合併及沒有未保留的工作，不要直接強制刪除。遠端分支可在確認無人依賴後由 GitHub PR 頁刪除。

## 5. 本機測試與 GitHub Actions

### 5.1 本機測試選擇

| 目的 | 指令 |
| --- | --- |
| 本機 Lint | `pre-commit run --from-ref origin/develop --to-ref HEAD` |
| 查看 workflows | `xmake workflow list` |
| 針對 pipelined SM 設定 | `xmake f -m debug --workflow=simtix.pipelined_sm` |
| 建置 | `xmake` |
| 執行目前選定的測試 | `xmake test` |
| OpenCL workflow（官方範例） | `xmake workflow run opencl --profile=debug --jobs=8` |
| 規劃 Regression（不執行） | `xmake workflow regression --profile=debug` |
| 執行 Regression | `xmake workflow regression --profile=debug --execute` |
| 完整 Debug Regression（團隊驗證用） | `xmake workflow regression --profile=debug --execute --jobs=4 --all` |
| 驗證 workflow 定義 | `xmake workflow check` |
| workflow 工具隔離測試 | `xmake lua xmake/tests/workflow.lua` |

`xmake test` 只執行目前設定所選擇的測試，不等同於完整 Regression。選擇與任務相符的 workflow；若同時操作不同配置，依官方 CONTRIBUTING 使用獨立 `XMAKE_CONFIGDIR` 及輸出目錄，避免互相干擾。

### 5.2 團隊 CI 合併條件

| 設定 | 團隊目前採用的規則 |
| --- | --- |
| Target branch | `develop` |
| Direct push / Force push | 禁止 |
| Pull request | 必須 |
| Required approvals | 0（不強制人工 Approve；仍鼓勵跨模組審查） |
| Required status check 1 | `Lint and plan regression` |
| Required status check 2 | `Regression (regression.debug)` |
| Up-to-date branch | 要求與最新 base 同步 |
| Bypass | 不設定例外 |
| Auto-merge | Repository 已由管理者啟用；每個 PR 個別選擇 |

原始 `FORMOSA regression` workflow 依變更影響範圍選擇測試；部分 workflow 變更會觸發完整 Regression。`Public CI` 是原始彙總 Job，但另一個 Docker 發布 workflow 有同名 Job，因此目前選擇上表兩個明確的檢查。Docker 發布相關 Job 若依條件正常 Skipped，不等於測試失敗；必要檢查出現意外跳過時仍須檢查原因，不得藉此繞過測試。

CI 用 GitHub Runner 執行，可在 Repository 的 Actions 或 PR 的 Checks 查看，不需要保持自己的 WSL 開啟。Regression Job 上限為 180 分鐘，不代表每次都需要三小時。

### 5.3 CI 失敗怎麼辦

1. 開啟 PR 的 Checks，進入失敗 Job，找到第一個實際失敗的步驟。
2. 記錄 commit、平台、指令、workflow、build directory、local overrides，以及 stdout/stderr（`xmake test -D` 可顯示路徑）。必要時依官方規範於獨立 build directory 重現。
3. 修正真正原因，在原本的工作分支重新測試、Commit、Push；同一個 PR 會自動更新。
4. 等新的 CI 結果；不要用重開 PR、略過測試或移除 Required Checks 來處理錯誤。

已知本機環境問題：首次完整 Regression 在互動式終端出現 QEMU 程序停止（`T`）；使用以下重導向後 3,043 項全部通過。這是團隊已驗證的替代執行方式，不是官方規定，確切 Signal 尚未確認。若要執行，建議在 Bash 中使用子 Shell 啟用 pipefail，以保留失敗的 exit status：

```bash
(set -o pipefail; xmake workflow regression --profile=debug --execute --jobs=4 --all </dev/null 2>&1 | tee /tmp/formosa-regression.log)
```

`/tmp` 不是永久存放位置，重要紀錄應另外保存；不要把整份龐大生成紀錄直接加入 Git。

## 6. 分支落後與 Merge Conflict

若別人的 PR 先合併，自己的 PR 可能需要更新才能合併。確認工作目錄乾淨後，在自己的工作分支執行：

```bash
git switch feature/scheduler
git status
git fetch origin
git merge origin/develop
```

若沒有衝突，重新執行相關本機測試，再 `git push`。若有衝突：

1. 使用 `git status` 確認衝突檔案，在編輯器逐段整合兩方修改。
2. 不清楚另一方程式意圖時先聯絡作者，不可直接選擇保留自己所有修改。
3. 修正後 `git add <已修正的檔案>`，執行 `git merge --continue`，測試後 `git push`。
4. 若尚未完成合併且需要取消，可使用 `git merge --abort`。

團隊預設採 Merge 方式更新已共享的工作分支，不要求 Rebase，也不需要 Force push。更新 `develop` 後 CI 可能重跑，屬於嚴格合併條件的正常結果。

## 7. 實驗、程式碼與文件品質

- 本機測試通過只是提交的基本條件，不能以此替代 CI；CI 通過也不能代替 GPGPU 實驗正確性驗證。
- 效能比較應記錄 baseline / experiment commit、model、kernel / input、lane 數、SM 配置、build profile、執行指令、counter 定義、輸出正確性與結果。兩個模型比較時保持相同實驗條件，必要時附可手算案例。
- 記錄失敗、timeout、slowdown 與假設未確認的情況，不只呈現正向結果。正式更新 Baseline 時須重跑對照實驗並記錄變更。
- 官方 CONTRIBUTING 要求避免任意修改 `third-party/` vendored code、只改生成檔不更新來源設定，以及 dependency repository URLs。新增測試應放在所屬模組的 Xmake 定義，suite selectors 由 `workflows.lua` 管理。
- 不提交 `build/` 等可再生的產物、私人本機設定或大量原始紀錄（除非已與團隊確認確有需要）。公開報告、開發紀錄與上游 PR 建議使用英文，正式繳交依課程公告。

## 8. 上游同步與官方 PR（由團隊協調）

`git fetch upstream` 只抓取上游資訊，不會改動工作目錄或團隊 `develop`。可用以下指令查看官方相對於團隊整合分支的新增歷史：

```bash
git fetch upstream
git log --oneline origin/develop..upstream/main
```

若只是維護官方同步副本，且自己的 `main` 無獨立修改，可在確認工作目錄乾淨後執行（由負責人協調）：

```bash
git switch main
git fetch upstream
git merge --ff-only upstream/main
git push origin main
```

這不會更新 `develop`。不要在效能比較期間任意把官方新版本合併進 `develop`；若官方修正影響專題，先評估再決定整合方式。

正式向上游貢獻時，不必先把 `develop` 合併至自己的 `main`。建議從最新官方版本建立乾淨的提交分支，只挑選與該項貢獻相關的 commits（必要時整理 patch），重新測試，再建立跨 Repository PR。例如：

```bash
git fetch upstream
git switch -c upstream/scheduler upstream/main
# 挑選經確認的功能 commit，例如 git cherry-pick <commit-sha>
# 解決衝突、重新驗證後再 push
git push -u origin upstream/scheduler
```

此處 `upstream/scheduler` 是本機分支名稱，仍然 Push 到自己的 `origin`。不得直接照搬未確認的 commit，亦不要把團隊專用 CI 設定或測試驗證歷史提交給上游。

官方 PR Base Repository：`FORMOSA-GPGPU/formosa`；Base Branch：`main`。依官方 CONTRIBUTING，上游有內部審查及同步流程；審查進行中不要關閉 PR，批准後不要追加 commit，有進一步修改需求先詢問維護者或另開 PR。

## 9. 提交前檢查表

- [ ] 工作分支從團隊 `develop` 建立，沒有修改 `main`。
- [ ] 變更範圍符合分工，沒有夾帶無關檔案。
- [ ] 已通過本機 pre-commit Lint 檢查。
- [ ] 已完成相關本機測試並附可重現的指令與結果。
- [ ] 若涉及實驗，已記錄 commit、設定、正確性與效能數據。
- [ ] PR base 為 `JackChang92318/formosa:develop`。
- [ ] CI 通過、沒有衝突，並滿足最新 base 的要求。
- [ ] 所有秘密資訊、臨時測試及不應提交的生成檔已排除。

## 10. 建置與驗證紀錄

截至 2026-12-10，團隊維護者已完成：

- Nix / direnv 環境、Configure、Build 與基礎 Test。
- 完整本機 Debug Regression：**3,043 / 3,043 passed；0 failed；1473.782 s（Xmake 報告的測試耗時）**。
- [PR #1](https://github.com/JackChang92318/formosa/pull/1)：CI 觸發範圍新增 `develop`，雲端 CI 通過並合併。
- 直接 Push 至 `develop` 被拒絕，工作分支 Push 成功（管理者本機驗證）。
- [PR #2](https://github.com/JackChang92318/formosa/pull/2)：驗證 CI 正常成功、刻意失敗、恢復後成功並合併；最終 0 files changed。

仍有驗證限制：Ruleset 詳細設定與 Auto-merge 設定由管理者在網頁完成；查詢結果已確認 PR #2 合併，但未能獨立判定合併方式是否確為 Auto-merge，也未獨立確認 CI 失敗時的合併阻擋畫面。Push 後自動建立 PR 的機制尚未實作，本手冊不要求安裝或使用此功能。

## 11. 參考文件

- [團隊 Repository（develop）](https://github.com/JackChang92318/formosa/tree/develop)
- [官方 README（固定 Baseline）](https://github.com/FORMOSA-GPGPU/formosa/blob/8cfb9d9788acb808349ea19f29c368241af3bbe4/README.md)
- [官方 CONTRIBUTING（固定 Baseline）](https://github.com/FORMOSA-GPGPU/formosa/blob/8cfb9d9788acb808349ea19f29c368241af3bbe4/CONTRIBUTING.md)
- [團隊 Regression Workflow](https://github.com/JackChang92318/formosa/blob/develop/.github/workflows/formosa-regression.yml)
- [團隊 Actions](https://github.com/JackChang92318/formosa/actions)

本手冊的官方指令與限制已對照團隊 `develop` 的 README、CONTRIBUTING 及 regression workflow。分支命名、提交前檢查表、實驗紀錄方式與上游分支策略是團隊建議規範；如需調整，透過團隊討論及正常 PR 流程維護本手冊。
