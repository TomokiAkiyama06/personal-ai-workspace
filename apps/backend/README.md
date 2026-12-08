# Backend

Personal AI Workspace の Core Backend です。
[PAW-020](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/17) で、後続の Issue が載る最小の Application Skeleton を実装しました。
Login・Session・Password の Policy と、Owner の Token を受け取る Endpoint は [PAW-022](#login--session--password-policy) で実装しました（Passkey の登録・強制と Step-up の Passkey は PAW-023）。
RBAC と Audit（PAW-025）、Task の Lifecycle と永続化（[PAW-032](#agent-task-lifecycle)、HTTP の Endpoint はまだありません）、Task Queue・Budget・Loop 検知（[PAW-033](#task-queue--budget--loop-検知)）、Tool Broker と Capability Policy（[PAW-031](#tool-broker--capability-policy)、HTTP の Endpoint はまだありません）、Memory の PostgreSQL Schema（[PAW-040](#memory--conversation-schema)）、
最小の `users` Table と Owner の初期設定・復旧のコマンド（[PAW-021](#owner-の初期設定と復旧)）を実装済みです。Memory の Journal と背景の整理は [PAW-041](#immediate-journal--background-consolidation) で実装済みです。Memory の検索（Hybrid Retrieval。[PAW-043](#hybrid-retrieval)、HTTP の Endpoint はまだありません）も実装済みで、Conflict の整理は PAW-042 以降です。
Shared Memory の管理（Owner / Admin の作成・編集・削除・復元、Candidate の承認、Agent の自動昇格の拒否、System Policy の優先。[PAW-046](#shared-memory-administration)、HTTP の Endpoint はまだありません）も実装済みです。
Research の一時保存（[PAW-050](#research-scratch-store)、24 時間 TTL、期限切れを消す Janitor つき、HTTP の Endpoint はまだありません）と、Research Provider の Adapter Interface（[PAW-051](#research-provider-adapter)、実際の Provider（Direct Web、Docs、GitHub、OpenCode）はまだありません）と、外部の検索へ送る Query の最小化と送信の Audit（[PAW-053](#research-privacy-filter)。Audit は [#87](#audit-の永続化issue-87) で `audit_events` に永続化済み。方式は Decision 0023（Approved、2026-09-26）で決めています）も実装済みです。
Claim と Source の対応・回答や Task からの追跡（[PAW-052](#evidence--claim-provenance)、HTTP の Endpoint はまだありません）も実装済みです。
Project の作成・招待制の Membership・Lifecycle（Active / Archived / Pending deletion / Deleted）は [PAW-026](#project-crud--membership--lifecycle) で実装済みです（Service のみ。HTTP の Endpoint と Session はまだありません）。
DAG Agent Orchestrator（Task を Dependency DAG へ分解し、独立した Node を並列に実行し、Node ごとに Retry / Escalate し、Sub-Agent が親の権限と予算を超えない。[PAW-034](#dag-agent-orchestrator)、Agent の Runtime は Protocol で実際の Runtime は別の Issue、HTTP の Endpoint はまだありません）と、削除待ちの Project の Task を周期的に止める Loop も実装済みです。

Memory の Markdown Projection（PostgreSQL を正本として、公開範囲ごとの Directory へ diff-friendly な Markdown を書き、失敗を Audit と終了コードで通知する。[PAW-045](#memory-markdown-projection)、方式は Decision 0038（Approved、2026-09-28））も実装済みです。
GPU / Compute Resource Scheduler（KV Cache に応じた動的な並列数、Actual / Reserved の VRAM と Safety Headroom、5 つの Resource class、Memory Worker の Unload と Embedding / Reranker の CPU fallback、Exclusive、Local / Cloud の振り分け）は [PAW-036](#gpu--compute-resource-scheduler) で実装済みです（Library と読み取り専用の確認 Command のみ。Application の Lifespan にはまだ組み込んでいません。選択は [Decision 0037](../../docs/decisions/0037-gpu-compute-scheduler.md)（Approved））。その上の Kaggle / Full GPU Mode（Local GPU の Task の Hold と Drain、Model の Unload、VRAM 解放の確認、終了後の Reload と再開）は [PAW-037](#kaggle--full-gpu-modepaw-037) の Service です（HTTP の経路はまだありません。選択は [Decision 0055](../../docs/decisions/0055-kaggle-full-gpu-mode.md)（Approved））。

Workspace 共有の Codex / Claude Connection（Credential は不透明な Handle だけ）、User 別 Quota、User と Task への利用量の帰属は [PAW-030](#shared-codex--claude-connection) で実装済みです（Service のみ。実 Adapter と HTTP の Endpoint はまだありません。Quota の意味・期間・実行中の Task の扱いは [Decision 0016](../../docs/decisions/0016-shared-connection-adapter-policy.md)（Approved、2026-09-26）に従います）。
Project への Repository の登録（GitHub から clone、Ubuntu 上の既存 Repository、新規作成）と、User ごとに分離した Checkout は [PAW-027](#repository-registration--per-user-checkout) で実装済みです（Service のみ）。
Linux User ごとの GitHub 接続状態（`gh auth status`）の認識と、GitHub への新規作成（`create_github`）を対象 User 自身の Identity で実行する経路は [PAW-028](#github-user-connectiongh-auth) で実装済みです（Service のみ。Migration・新しい Capability はありません）。
System Health / Observability の Backend（PostgreSQL・GPU と Model・Task Queue・Memory Worker・Codex / Claude の接続・Connection Reaper・Recovery Backup・Memory Projection・Audit retention の状態、Downsampling する時系列、Severity の変化の Event、`/api/v1/system/health*`）は [PAW-066](#system-health--observability) で実装済みです（通知と UI はまだありません。選択は [Decision 0059](../../docs/decisions/0059-system-health-observability.md)（Approved））。
User の招待（invite-only registration）、信頼済み端末からの QR / リンクによる新規端末の追加（Owner / Admin は信頼済み端末の承認が必須）、User の状態（Invited / Active / Pending deletion / Deleted）の遷移は [PAW-024](#user-invite--device-pairing--lifecycle) で実装済みです（Backend だけ。値と流れは [Decision 0033](../../docs/decisions/0033-user-invitation-and-device-pairing.md)（Approved、2026-09-28。判断点 12 は確認 Code を要る形に変更）のとおり）。

[Architecture](../../docs/ARCHITECTURE.md) に基づき、最終的に以下の機能を Backend 側で扱います。

- Core API と Session、Project / Repository の管理
- Authentication、RBAC、Capability による権限判定
- Agent Orchestrator と Task の状態・実行管理
- Memory の保存・検索・アクセス制御
- Tool Broker を通じた Tool 実行と Credential の分離

[Web](../web/README.md) と [CLI](../cli/README.md) は同じ Backend API を利用します。
権限の最終判定は Backend が行います。
Core Backend は GPU 非依存とし、Local Model Runtime を停止できる構造にします。

## 技術構成

[Decision 0003](../../docs/decisions/0003-backend-cli-web-implementation-stack.md) で承認された構成です。

| 領域 | 選択 |
| --- | --- |
| 言語 / Framework | Python 3.13、FastAPI + Uvicorn、Pydantic v2 |
| DB | PostgreSQL、SQLAlchemy 2.x（async）+ psycopg 3、Alembic |
| Test / Lint | 標準 `unittest`、Ruff |
| Package 管理 | uv + `pyproject.toml`（依存は完全一致で固定） |

Password の Hash は `argon2-cffi`（Argon2id。PAW-022 で加えた Package で、`pyproject.toml`、`.pre-commit-config.yaml`、`.github/requirements-ci.txt` に完全一致で固定しています）です。
pgvector は Memory Schema（PAW-040）の Migration が `vector` extension として有効にします。
Python 側の Package（`pgvector-python`）は使わず、`paw_backend/memory/vector.py` の Column 型だけで扱います。

## 構成

```text
apps/backend/
├─ pyproject.toml          # 依存（完全一致で固定）と Ruff 設定
├─ alembic.ini             # Alembic 設定（DB URL は持たない）
├─ migrations/             # env.py と Revision（0001 は空の Baseline、0021 は users / setup_tokens、0022 は Password / Session / Login Throttle / 認証 Policy、0023 は Passkey / Passkey の Challenge / Session の Gate、0026 は Project、0027 は Repository 登録・Remote・Checkout、0030 は Shared Connection・Quota・Usage、0031 は Tool Approval、0033 は Queue / Budget / Loop、0034 は DAG Agent Orchestrator（Plan・DAG・Node の試行）、0040 は Memory Schema、0041 は Memory Journal / Consolidation Queue、0042 は Memory の鮮度の Job の Index、0043 は `memory_versions` の全文検索の Index、0046 は Shared Memory Candidate、0050 は Research Scratch、0052 は Evidence / Claim Provenance、0071 は Memory の Status / Stale 状態の変更履歴、0083 は `tasks (project_id, state)` の Index、0085 は Task の Working Set、0087 は外部送信の Audit の `audit_events.details`、0108 は他の Account の Passkey の Reset（`admin_reset`）と 1 回限りの Password 再設定 Token（`password_reset`）とその発行の関数、0124 は招待・端末の Pairing・User の状態の履歴、0133 は Node の試行の Placement（Local / Cloud と Agent・Model）と Cloud の外部送信の Audit の対応、0147 は `memory_versions.content` の長さの上限（20,000 文字）、0154 は承認つきの Pairing の Session の Passkey の登録（`device_pairings.passkey_allowance_ended_at`）、0066 は System Health の時系列・Event と `connection_usage` の実行中の行の部分 Index、0183 は System Health が数える Agent の OOM と Escalation（`agent_incidents`）、0188 は保存される通知と User ごとの既読・非表示、0189 は Local の Model での実行の使用量（`local_usage`、0191 は Update の保守（`deploy_maintenance`。ある間は Task が始まらない））と `agent_incidents.task_id`、0193 は Tool の承認の「このタスクの間は許可」（`tool_task_grants`・`tool_task_grant_uses`）、0194 は共有 Connection の CLI の Session の行（`connection_usage.session`。実行中も Turn ごとの Token を持てる）
├─ paw_backend/
│  ├─ app.py               # create_app(settings)
│  ├─ config.py            # PAW_ 環境変数から読む Settings
│  ├─ server.py            # Uvicorn 起動（TLS 設定）
│  ├─ db.py                # 非同期 Engine / Session、Readiness 確認、中断できる接続（`fetch_abortable`、`run_abortable`）
│  ├─ events.py            # プロセス内 Event Bus と Heartbeat
│  ├─ errors.py            # 共通の Error Response
│  ├─ middleware.py        # Request ID、Host 検証、Security Header
│  ├─ security.py          # Host / Origin の判定
│  ├─ authz/               # Role・Capability・認可の判定と Audit Event（PAW-025）、子 Agent の Grant の導出（`delegation.py`、PAW-034）
│  ├─ auth/                # Login、Session、Password（Argon2id）、Backoff、Step-up、認証 Policy、CSRF の Origin 検査（PAW-022）。`stepup.py` は重要操作の Passkey Step-up の判定（PAW-023）
│  │  ├─ passkeys/         # Passkey（WebAuthn）: Ceremony の検証、Challenge、登録・認証・失効、Passkey の Step-up の Verifier、Tool Broker の強い承認の Step-up（PAW-023）
│  │  └─ onboarding/       # 招待、QR / リンクの端末の Pairing、User の Lifecycle（削除・復元）、1 回限りの Token（PAW-024）
│  ├─ identity/            # 最小の users、One-time Token。`redeemer.py` は Web 側、`operator.py`（Owner の作成・Token の発行）は cli だけが使う（PAW-021）
│  ├─ cli/                 # server-local の管理コマンド `python -m paw_backend.cli`（PAW-021。`deploy-*` は PAW-068。`audit-retention-*` は Issue #117、`memory-projection-*` は PAW-045、`compute-status` は PAW-036、`user-erasure-run` は Issue #127、`runtime-config-check` は Decision 0093）
│  ├─ compute/             # GPU / Compute Resource Scheduler: 読み取り専用の GPU Probe、VRAM の勘定、KV Cache の Admission、縮退と常駐、Exclusive、Hybrid の Runtime（PAW-036）、Kaggle / Full GPU Mode（PAW-037）
│  ├─ orchestrator/        # DAG Agent Orchestrator: Plan、Scheduler、DAG の永続化と Fencing、Runtime の Protocol、Tool・Budget の Gateway、Project 削除の Sweep（PAW-034）、worktree と統合の継ぎ目 `workspaces.py`（PAW-035）
│  ├─ integration/         # Parallel Worktree / Integration Node: Worker ごとの worktree・branch、integration branch への統合と Conflict の検知、統合後の Test → Evaluator → Review の Gate（PAW-035）、Gate を通った `target` の Push と PR の作成（#132）
│  ├─ tasks/               # Agent Task の状態遷移と永続化（PAW-032）。`project_gate.py` は Project の状態 Gate の Protocol（Issue #83）
│  │  └─ queueing/         # Task Queue、Budget、Loop 検知、Escalation の判断（PAW-033）
│  ├─ memory/              # Memory / Conversation の Model、ACL 条件、vector 型、Pin / Importance / Status / Stale 変更の Actor（PAW-040、#90）、全文検索の式 `fulltext.py`（PAW-043）
│  │  ├─ journal/          # Immediate Journal と Background Consolidation: Journal、Queue、Consolidator、Worker の契約（PAW-041）
│  │  ├─ shared/           # Shared Memory の管理: Service、Candidate、Rule 関数、Policy の優先（PAW-046）
│  │  ├─ retrieval/        # Hybrid Retrieval: 権限の解決、SQL Prefilter、Keyword + Vector、Rerank、重複・矛盾（PAW-043）
│  │  ├─ versioning/       # Memory の Relation・手動編集の Version（Optimistic Lock）・Revalidate、鮮度の Job（Stale Candidate、期限、Session 終了）（PAW-042）、編集で写す出典と会話 / Task から由来する Version の検索（#128）
│  │  └─ projection/       # Memory Markdown Projection: 決定的な Renderer、Snapshot の読み取り、安全な Writer（0700 / 0600、Link を辿らない）、実行と Audit（PAW-045）
│  ├─ recovery/            # Recovery Repository: 形式（JSON・Manifest・Checksum）、列の Allow-list の Snapshot、Renderer、Checkout（Marker・Lock）、git（Fast-forward の Push だけ）、Backup、Dry run が既定の Restore（PAW-047）
│  ├─ projects/            # Project、Membership（招待制）、Lifecycle（PAW-026）、管理者向けの全 Project 一覧（Issue #84）。`task_gate.py` は Task Lane に渡す Project の状態 Gate（Issue #83）、`task_stop.py` は Delete 開始時の Task 停止
│  ├─ deploy/              # Update の保守（受付停止・Drain・再開）、DB の復旧点（作成・隔離した検証・復元）、その Audit（PAW-068）。Command は `cli/deploy.py`
│  ├─ health/              # System Health: Component ごとの Source（読み取りだけ）、Monitor、時系列と Event の Store（PAW-066）
│  ├─ connections/         # Shared Codex / Claude Connection: Adapter の Interface、Secret（Handle）、User 別 Quota、利用量の帰属（PAW-030）
│  ├─ repositories/        # Repository の登録、Remote、User ごとの Checkout、Path の安全性、git の安全な実行（PAW-027）
│  ├─ research/providers/  # Research Provider の Adapter Interface と Broker（PAW-051）
│  ├─ research/privacy/    # Research の Privacy Filter: Query の最小化と外部送信の Audit（PAW-053、永続の Sink は #87）
│  ├─ research/scratch/    # Research Scratch Store: 24 時間 TTL の一時保存と、期限切れを消す Janitor（PAW-050）
│  ├─ research/provenance/ # Evidence / Claim Provenance: Claim と Source の対応、回答・Task からの追跡（PAW-052）
│  ├─ tools/               # Tool Broker、Capability Policy、Approval（PAW-031）
│  └─ api/
│     ├─ deps.py           # FastAPI Dependency
│     └─ v1/               # /api/v1 の Router（health、events、auth、passkeys、accounts、system_health、compute、usage、projects、memory、tasks、notifications）
├─ deploy/systemd/         # Audit の保存期間・退避（Issue #117）、Memory Markdown Projection（PAW-045）、Recovery Repository の Backup（PAW-047）の定期実行の Unit File の例、Main の LLM の Runtime の Unit の例（Issue #182）、Backend の Unit の例（PAW-068）
├─ deploy/release/        # Release の Tool `paw_release.py`（標準 Library だけ）と設定の例（PAW-068）
├─ deploy/ssh-git-wrapper/ # SshGitRunner の Forced Command の Wrapper と配備の手順（Issue #134）
└─ tests/                  # unittest
```

新しい機能は `api/v1/` に Router を追加して `api/v1/__init__.py` へ登録します。
ORM Model は `paw_backend.db.Base` を継承し、Alembic Revision で Schema を変更します。

## 開発

`uv` と Python 3.13 が必要です。`.venv` は `.gitignore` 済みです。

```bash
cd apps/backend
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -e . --group dev

export PAW_DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/paw
.venv/bin/alembic upgrade head
.venv/bin/python -m paw_backend          # または .venv/bin/paw-backend
```

Test と Lint は Repository の CI と同じコマンドです。

```bash
.venv/bin/python -m unittest discover -s tests -t .
.venv/bin/ruff format --check . && .venv/bin/ruff check .
```

Repository 全体の検証は `python .github/scripts/run_ci.py` です（[CI](../../.github/CI.md) を参照）。
実 PostgreSQL に対する Test は `PAW_TEST_DATABASE_URL` を設定した場合だけ実行し、未設定では Skip します。
GitHub Actions は使い捨ての PostgreSQL を起動してこの変数を渡すため、CI ではこれらの Test も実行されます。
この Test は Migration を `head` へ上げて `base` へ戻すため、ローカルでも使い捨ての Database を指定してください。
Database には pgvector が必要です（CI は `pgvector/pgvector:pg18` を使います）。承認の要求と使用（`Database.transact_abortable`。Tool Broker の経路）は `transaction_timeout` を使い、**PostgreSQL 18 以上（human 決定済み 2026-09-25）** が必要です。Migration の実行には `CREATE EXTENSION` の権限が要ります。

## 設定

設定はすべて `PAW_` から始まる環境変数で渡します。Repository に Secret や既定の認証情報は置きません。
不正な値による起動エラーには、値（DB URL のパスワード等）を含めません。

| 変数 | 既定値 | 内容 |
| --- | --- | --- |
| `PAW_HOST` / `PAW_PORT` | `127.0.0.1` / `8000` | Listen する Address |
| `PAW_TLS_CERTFILE` / `PAW_TLS_KEYFILE` | なし | 両方を指定すると Uvicorn が HTTPS を終端する |
| `PAW_ALLOW_PLAINTEXT_HTTP` | `false` | Loopback 以外で TLS なしの起動を許可する（下記） |
| `PAW_HSTS_MAX_AGE_SECONDS` | `31536000` | `Strict-Transport-Security` の max-age。HTTPS の Response にだけ付ける。`0` で付けない |
| `PAW_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` | 許可する `Host`（Comma 区切り、Port なし）。Reverse Proxy 経由では公開 Host 名を含める |
| `PAW_ALLOWED_ORIGINS` | 空 | WebSocket を開いてよい Origin と、状態を変える Request（`POST` / `PUT` / `PATCH` / `DELETE`）を送ってよい Browser の Origin（Comma 区切り、例 `https://paw.example.org`）。Request 自身の Origin（外部の Scheme、Host、Port が同じ）は常に許可（状態を変える Request の検査。WebSocket は Host の Authority だけを見ます） |
| `PAW_WEB_DIST_DIR` | なし | Build 済みの Web App（`apps/web` の `npm run build` が作る `dist` の絶対 Path。`index.html` を含むこと）。設定すると同じ Origin で配信する（下記「Web App の配信」）。未設定では API だけ |
| `PAW_SHUTDOWN_TIMEOUT_SECONDS` | `5` | 停止時に開いたままの SSE / WebSocket を待つ秒数。超えると切断する |
| `PAW_ORCHESTRATOR_WORKERS` | `1` | Orchestrator を組み立てたときに Lifespan が動かす Worker（`Orchestrator.serve`）の数（0〜8。0 で動かさない。[Decision 0086](../../docs/decisions/0086-orchestrator-worker-start.md)、Proposed） |
| `PAW_DATABASE_URL` | なし | `postgresql://` または `postgresql+psycopg://`。未設定でも起動する |
| `PAW_DATABASE_TIMEOUT_SECONDS` | `3` | 接続と Readiness 確認の Timeout |
| `PAW_DATABASE_POOL_SIZE` | `5` | Connection Pool のサイズ |
| `PAW_MIGRATION_DATABASE_URL` | なし | Migration 専用の接続先（Schema の Owner の Role）。設定すると Alembic は `PAW_DATABASE_URL` の代わりにこれを使う。認可・Audit の節を参照 |
| `PAW_APP_DATABASE_ROLE` | なし | Web の Application が接続する PostgreSQL の Role 名（英数字と `_`、63 文字まで。`public`、`pg_` で始まる名前、`postgres` などの予約名は拒否）。Audit Table の Migration が、実在するこの Role に INSERT と SELECT だけを与える（存在しなければ Migration が失敗する）。Migration `0021` は `users` / `setup_tokens` について Token の使用に必要な最小限の権限だけを与える |
| `PAW_DATABASE_READINESS_CACHE_SECONDS` | `1` | Readiness の結果（失敗を含む）を再利用する秒数。`0` で再利用しない |
| `PAW_DEPLOY_ADMIN_DATABASE_URL` | なし | Update の復旧点の検証と復元（`deploy-restore-point-verify` / `-restore`）が Database を作成・改名・削除する接続先（`CREATEDB` を持ち Workspace の Database を所有する Role。普通は Migration の Role で `postgres` Database に接続）。[Deploy / Update / Rollback](#deploy--update--rollbackpaw-068)（Decision 0079） |
| `PAW_DEPLOY_RESTORE_TEMPLATE` | なし | 復旧点の検証と復元の Database を、`template0` の代わりにこの Template の Copy で作る（Issue #312）。Superuser が一度だけ作る、`IS_TEMPLATE` で、Workspace の Database が使う Extension（`vector`）だけを入れた Database（例 `paw_restore_template`）。設定すると Dump の `EXTENSION` と `COMMENT - EXTENSION` を除いて `pg_restore` する。Superuser でない Role（`paw_owner`）が `vector` を含む Dump を戻すには必須。[復旧点の Template](#復旧点の-templateissue-312) |
| `PAW_OPERATOR_DATABASE_URL` | なし | Owner の管理コマンド（`python -m paw_backend.cli`）の接続先（Token を作れる Role）。未設定のときだけ `PAW_DATABASE_URL` を使い、警告する。[Owner の初期設定と復旧](#owner-の初期設定と復旧) |
| `PAW_OPERATOR_DATABASE_ROLE` | なし | 上の Role 名（`PAW_APP_DATABASE_ROLE` と同じ検証）。Migration `0021` が、実在するこの Role に管理コマンドの権限を与える |
| `PAW_SETUP_TOKEN_TTL_SECONDS` | `1800` | Owner の Setup / Recovery Token の有効期間（60〜14400 秒） |
| `PAW_SETUP_TOKEN_MAX_ATTEMPTS` | `5` | 1 つの Token に許す試行回数（1〜20）。使い切った Token は無効になる（Admin・User の Password 再設定 Token にも適用） |
| `PAW_PASSWORD_RESET_TOKEN_TTL_SECONDS` | `86400` | Owner / Admin が他の Account の Passkey を Reset したときに発行する、1 回限りの Password 再設定 Token の有効期間（600〜259200 秒）。[他の Account の Passkey の Reset](#他の-account-の-passkey-の-reset108) |
| `PAW_INVITATION_TTL_SECONDS` / `PAW_PAIRING_TOKEN_TTL_SECONDS` | `259200` / `600` | 招待 Token の有効期間（600 秒〜14 日）と、Pairing Token・承認待ちの有効期間（60〜3600 秒。要件の初期値は 10 分）。試行の上限は `PAW_SETUP_TOKEN_MAX_ATTEMPTS` を共有する。[User Invite / Device Pairing / Lifecycle](#user-invite--device-pairing--lifecycle)（Decision 0033、Approved） |
| `PAW_PASSWORD_HASH_TIME_COST` / `PAW_PASSWORD_HASH_MEMORY_KIB` / `PAW_PASSWORD_HASH_PARALLELISM` | `3` / `65536` / `4` | Argon2id の Parameter（RFC 9106 の 2 番目の推奨）。メモリは 19456〜1048576 KiB（OWASP の最小以上）。[Login / Session / Password Policy](#login--session--password-policy) |
| `PAW_PASSWORD_HASH_CONCURRENCY` | `2` | 同時に計算する Hash の数（1〜16）。待つ Job は最大 64 で、超えると 503 |
| `PAW_SESSION_IDLE_DAYS` / `PAW_SESSION_REMEMBER_DAYS` / `PAW_SESSION_ABSOLUTE_DAYS` | `30` / `90` / `90` | 通常 Session の無操作の上限、Remember Me の上限（無操作も絶対も）、通常 Session の絶対の上限（日）。前 2 つは要件、絶対の上限は [Decision 0015](../../docs/decisions/0015-login-session-password-policy.md) で承認された値 |
| `PAW_SESSION_TOUCH_INTERVAL_SECONDS` | `60` | Session の最終利用日時を書く間隔の下限（秒） |
| `PAW_SESSION_COOKIE_SAMESITE` | `strict` | Session Cookie の `SameSite`（`strict` / `lax`）。`Secure` と `HttpOnly` は常に付く |
| `PAW_LOGIN_ACCOUNT_FREE_ATTEMPTS` / `PAW_LOGIN_SOURCE_FREE_ATTEMPTS` | `5` / `20` | Account と接続元で、Lock が始まる試行の番号（要件: 5 回目で約 30 秒） |
| `PAW_LOGIN_BACKOFF_SECONDS` | `30,60,300,900,3600` | Lock の長さ（Comma 区切りの秒。各 1〜86400、減らない。最後を繰り返す） |
| `PAW_LOGIN_DECAY_SECONDS` | `86400` | 試行がなければ Counter を忘れるまでの秒 |
| `PAW_REDEEM_SOURCE_FREE_ATTEMPTS` / `PAW_REDEEM_GLOBAL_FREE_ATTEMPTS` | `5` / `30` | Token の受け取りで、接続元ごとと全体の、Lock が始まる試行の番号 |
| `PAW_REDEEM_BACKOFF_SECONDS` / `PAW_REDEEM_DECAY_SECONDS` | `60,300,900,3600` / `900` | 同、Lock の長さと数え直しの秒 |
| `PAW_PASSKEY_RP_ID` / `PAW_PASSKEY_ORIGINS` | なし | WebAuthn の Relying Party ID（Domain）と、Browser が Ceremony を実行してよい Origin の完全一致（Comma 区切り、最大 8）。**両方か、どちらもなしか**。なしのとき Passkey の機能は切れ、要求は強制されない。[Passkey / Step-up](#passkey--step-up) |
| `PAW_PASSKEY_RP_NAME` / `PAW_PASSKEY_CHALLENGE_TTL_SECONDS` | `Personal AI Workspace` / `300` | Authenticator に見せる名前と、Challenge に答えられる秒（30〜900） |
| `PAW_SCRATCH_PURGE_INTERVAL_SECONDS` | `3600` | 期限切れの Research Scratch Item を消す Janitor の間隔（秒）。`0` で Janitor を止める（期限切れの行が DB に残り続ける）。それ以外は 60〜86400。DB が未設定のときも起動しない。[Janitor](#janitor期限切れの削除) |
| `PAW_MEMORY_PROJECTION_DIR` | なし | Memory Markdown Projection の出力先（絶対 Path。例 `/srv/personal-ai/memory`）。未設定なら `memory-projection-run` は動かない。git の Work Tree の中・Home の中や上・Projection の Marker のない空でない Directory は拒否する。[Memory Markdown Projection](#memory-markdown-projection)（Decision 0038、Approved） |
| `PAW_SECRET_STORE_DIR` | なし | 共有の Codex / Claude の Connection の Secret Store の Directory（絶対 Path、Backend の User の 0700。例 `/var/lib/paw/secrets`）。主鍵は systemd の Credential `paw-secret-key`（`LoadCredentialEncrypted=`）。未設定なら Store なし。[Secret Store](#secret-storeissue-208decision-0087-の-12段階-4b-の-1)（Decision 0087、Approved） |
| `PAW_RECOVERY_REPOSITORY_DIR` / `PAW_RECOVERY_GIT_TIMEOUT_SECONDS` | なし / `300` | Recovery Repository（専用の Private Repository）の Clone の場所（絶対 Path。例 `/srv/personal-ai/recovery`）と、git の 1 Command の Timeout。未設定なら `recovery-backup-run` と `recovery-restore` は動かない。Home・Projection と重なる場所、Work Tree の最上位でない場所、Marker がなく空でない Checkout は拒否する。[Recovery Repository](#recovery-repositorybackup--restore)（Decision 0054、Approved） |
| `PAW_REPOSITORY_WORKSPACE_SUBDIR` | `workspaces` | Backend が作る Checkout の置き場所（`<home>/<この名前>/<project>/<repo>`）。1 つの安全な名前（[Repository 登録](#repository-registration--per-user-checkout)） |
| `PAW_REPOSITORY_EXISTING_ROOTS` | `{home}` | 既存 Repository を登録してよい Root（Comma 区切り、8 つまで）。各 Root は絶対 Path で `{home}`（先頭だけ）か `{user}` を含む（全員で共有する Directory は拒否）。**`[git] runner = "ssh"` の配備では `{home}/workspaces`**（`PAW_REPOSITORY_WORKSPACE_SUBDIR` を変えたときはその名前）にする: SSH の Wrapper は Root（`<home>/workspaces`）の外では git を動かさないので、既定の `{home}` のままだと、Root の外の Repository が登録の検査を通ってから最初の git で失敗する（Decision 0097 の 6、Issue #285）。既定は `subprocess` の配備のために変えない |
| `PAW_REPOSITORY_CLONE_HOSTS` | `github.com` | Clone してよい Host（Comma 区切り、8 つまで。小文字の DNS 名。IP Address は不可） |
| `PAW_REPOSITORY_MIN_LINUX_UID` | `1000` | Checkout の持ち主になれる Linux Account の最小の uid（`root` などの System Account を拒否する）。**Account を引くときに実際に適用される唯一の値**（`RepositoryService.from_policy` が同じ Policy から `LoginNameAccountDirectory` を組み立てる） |
| `PAW_REPOSITORY_GIT_TIMEOUT_SECONDS` / `PAW_REPOSITORY_CLONE_TIMEOUT_SECONDS` | `30` / `900` | git の Command / Clone の Timeout（秒）。超えると Process Group ごと止める。途中の Clone の予約は Clone の Timeout の 2 倍で古いとみなす |
| `PAW_REPOSITORY_SSH_HOST` / `PAW_REPOSITORY_SSH_PORT` | `127.0.0.1` / `22` | `SshGitRunner`（Issue #105、Decision 0029、承認済み）が接続する宛先。本番の呼び出し経路にはまだ配線していない（`SshGitRunnerPolicy.from_settings` が使う） |
| `PAW_REPOSITORY_SSH_CONNECT_TIMEOUT_SECONDS` | `10` | `ssh` の Handshake（接続・認証）だけの Timeout（秒）。呼び出し全体の Timeout は `PAW_REPOSITORY_GIT_TIMEOUT_SECONDS` / `_CLONE_TIMEOUT_SECONDS` と同じ値を使う |
| `PAW_REPOSITORY_SSH_KNOWN_HOSTS_PATH` | `/etc/paw/ssh_known_hosts` | 固定した Host Key の File（Trust On First Use にしない）。配備側が用意する |
| `PAW_HEALTH_SAMPLE_INTERVAL_SECONDS` | `30` | System Health の数値を時系列に入れる間隔（秒、10〜30。要件の直近 24 時間の粒度なので止められない）。DB が未設定のときは動かない。[System Health](#system-health--observability) |
| `PAW_HEALTH_RETENTION_DAYS` | `400` | 1 時間の集計と Severity の変化の Event を残す日数（366〜3650） |
| `PAW_HEALTH_GPU_PROBE` | `false` | Compute Scheduler を Application に組み込んでいない構成で、読み取り専用の GPU の Probe（`nvidia-smi --query-*` だけ）で GPU と VRAM を見る |
| `PAW_SANDBOX_OOM_STATUS` | `false` | Tool の Sandbox の `exec` を `paw-sandbox/v2` で送り、Command の間に Container の cgroup が OOM Kill を数えたか（`oom=1`）を Wrapper に尋ねる（[Decision 0092](../../docs/decisions/0092-runtime-oom-kill-detection.md) の 5、Issue #251）。`oom=1` の Tool の呼び出しは Node の試行を `AgentOutOfMemory` で終える。**すべての Account の Wrapper を `v2` を知るものに入れ替えてから** `true` にする（古い Wrapper は `v2` を `bad_protocol` で拒み、Sandbox が使えない失敗になる）。[`deploy/sandbox/README.md`](deploy/sandbox/README.md) |
| `PAW_RUNTIME_CONFIG_FILE` | なし | 本番の組み立ての設定 File（root の持ち物の TOML、推奨 `/etc/paw/runtime.toml`、`root:paw 0640`）の絶対 Path（[Decision 0093](../../docs/decisions/0093-production-runtime-config.md)、Approved、Issue #208）。起動の時に 1 回だけ読み、`[compute]`・`[local_model]`・`[ssh]`・`[git]`・`[sandbox]`・`[orchestrator]` に書いた部分だけを `create_app` に渡す（`paw_backend/runtime_config.py`）。File・その上の Directory・各 Command の `argv[0]` が root だけのものでない、不明な Key など、どの誤りでも起動しない（終了 Code 2、`Invalid runtime configuration: <section>.<key>: <理由>`、値は出さない）。未設定なら今までどおり何も組み立てず、WARNING を 1 回出す（既定の Path は探さない）。変えたら `python -m paw_backend.cli runtime-config-check <path>` で確かめてから再起動する |
| `PAW_EVENT_HEARTBEAT_SECONDS` | `15` | `system.heartbeat` の間隔 |
| `PAW_EVENT_QUEUE_SIZE` | `100` | 接続ごとの Event Queue。溢れた場合は古い Event を捨てる |
| `PAW_EVENT_MAX_SUBSCRIBERS` | `100` | 同時に接続できる SSE / WebSocket の数。超えた接続は SSE が 503、WebSocket が Close Code 1013 |
| `PAW_LOG_LEVEL` | `info` | Uvicorn の Log Level |

### 本番の組み立て（`PAW_RUNTIME_CONFIG_FILE`、Decision 0093）

[Decision 0093](../../docs/decisions/0093-production-runtime-config.md)（Approved、Issue #208）。`server.main()` は `PAW_RUNTIME_CONFIG_FILE` の TOML（本番は `/etc/paw/runtime.toml`、`root:paw 0640`）を起動の時に 1 回だけ読み（`paw_backend/runtime_config.py`）、書いた Section だけを `create_app` に渡します。未設定なら今までどおり何も組み立てず（Scheduler の経路は `503`、Orchestrator なし、git は `SubprocessGitRunner`）、WARNING を 1 回出します。

| Section | 組み立てるもの |
| --- | --- |
| `[compute]`（`nvidia_smi`・`gpu_index`・`restore_margin_mib`）、`[[compute.deployments]]`（`name`・`role`・`weights_mib`・`kv_pool_mib`・`runtime_mib`・`workspace_mib`・`kv_bytes_per_token`・`max_sequences`・`max_context_tokens`・`residency`・`cpu_fallback`・`initial`）、`[compute.deployments.commands]`（`gpu`・`unload`・`cpu`・`pids` の argv、`metrics_url`、`unit`） | `ComputeSetup`（`ComputeConfig`・`NvidiaSmiProbe`・`CommandModelControl`。`commands` がどこにも無ければ `control=None`） |
| `[local_model]`（`base_url`・`deployment`・`served_model`・`model_id`・`agent_label`。`[compute]` が要る） | `LocalModelSetup` |
| `[ssh]`（`identity_template`、既定 `/etc/paw/ssh-keys/{user}.key`） | `[git]` と `[sandbox]` の `ssh` が共有する `TemplateSshKeyDirectory`。接続先は `PAW_REPOSITORY_SSH_*` |
| `[git]`（`runner = "subprocess"` / `"ssh"`） | `git_runner`（`SshGitRunner`） |
| `[sandbox]`（`runner = "ssh"` / `"local_wrapper"`、`shim_base`、`shim_group`（Group の名前）、`idle_seconds`、local_wrapper は `wrapper`・`wrapper_options`） | `SandboxSetup`。`ssh` は `[git] runner = "ssh"` が要る |
| `[orchestrator.ladders]`（`planner`・`worker`・`researcher`・`reviewer`） | `OrchestratorConfig`。Label は有効な Runtime（`[compute]`+`[local_model]`+`[sandbox]` のときの `agent_label`）だけ。`PAW_DATABASE_URL` が要る |
| `[cloud]`（`enabled`（既定 `false`）・`single_user_only`（`true` だけ）） | 本番の `CloudPolicy`（`agents/cloud_policy.py` の `ConfiguredCloudPolicy`）の設定（[Decision 0099](../../docs/decisions/0099-claude-planner-and-node-assignment.md) の 2・7）。`enabled = true` は `PAW_DATABASE_URL` が要る。起動の Log に `cloud: enabled single_user` / `cloud: disabled` |
| `[agents.claude]` / `[agents.codex]`（`model`・`session_base`・`relay_command`） | CLI の Runtime の引数（Decision 0099 の 7）。Ladder に CLI の Label があれば `create_app` の `cli`（下） |
| `[orchestrator.assignment]`（Role ごとに `allowed`・`default`） | Plan の `agent` の候補と既定（Decision 0099 の 4・7）。`allowed` は Role の Ladder の中、`worker` に CLI の Label は不可、`reviewer` は `claude` と `codex` の両方、`default` は `allowed` の 1 つ（`reviewer` は省略可）。起動の Log に `assignment: yes` |

- Ladder に CLI の Label（`claude` / `codex`）を書くには `[cloud] enabled = true` と その `[agents.<name>]` が要り、Planner の Ladder に `codex` は書けない。CLI の Smoke（Decision 0099 の「PR の分け方」6）の後、Ladder が名指した CLI の Runtime を `create_app` が組み立てる（`agents/cli_wiring.py`: `ConfiguredCloudPolicy`・その `recheck_in` を `DagStore` の `cloud_send_check` に・Secret Store の上の Orchestrator 専用の `ConnectionService`（Session の Adapter は `SystemdLauncher`、Image の入口 `/opt/paw/start-claude` / `start-codex`、Egress `127.0.0.1:3128`）・`DatabasePrincipalDirectory`）。`PAW_SECRET_STORE_DIR` と、`session_base` が `PAW_CLI_SESSION_DIR` と同じことが要る（起動の検査）。Codex は確かめた版（`VERIFIED_VERSIONS`、今は `0.156.1` だけ。Decision 0101）以外では何も送らない。
- `ConfiguredCloudPolicy.allows` は (1) `[cloud].enabled`、(2) Agent が設定された CLI の Runtime でその Role の Ladder にある、(3) 配備の `active` の User がちょうど 1 人、(4) Task の Project が削除待ち（`pending_deletion` / `deleted`）でない、のすべてで `True`、分からなければ `False`。(3) は送る前の記録の Transaction の中でも数え直す（`recheck_in`、`identity/single_user.py` の `recheck_single_user_in`: 配備で 1 つの Advisory Lock を共有で取ってから数える）。User を作る・有効にする Transaction は同じ Lock を排他で取る。数え直しで断られた送信は何も書かず（`CloudSendRefusedError`）、`CloudGate` は `CLOUD_POLICY_DENIED` で送らない。

- File・その上の Directory・各 Command の `argv[0]`（Link の各段とその Directory、Script の `#!` の Interpreter を含む）・`nvidia_smi`・`wrapper` は root の持ち物で Group / Others が書けないこと、Shell の名前の `argv[0]` の拒否、Loopback だけの URL、不明な Key・Decision が値を決めた Key（Headroom・Timeout・並列数など）の拒否。どの誤りでも Backend は起動しません（終了 Code 2、`Invalid runtime configuration: <section>.<key>: <理由>`、値は出さない）。Secret は書けません（その Key がない）。
- 変えたら再起動の前に、配備の Host で `paw` として `backend.env` の環境で `python -m paw_backend.cli runtime-config-check /etc/paw/runtime.toml` を動かします（例 `systemd-run --uid=paw --pipe --wait --quiet -p EnvironmentFile=/etc/paw/backend.env /opt/paw/current/venv/bin/python -m paw_backend.cli runtime-config-check /etc/paw/runtime.toml`。`[orchestrator]` は `PAW_DATABASE_URL` が要る）（同じ検査、有効な部分の一覧を値なしで出す。起動・DB・Command の実行はしない。0 / 1 / 2）。
- 例・Helper・polkit の規則は `deploy/runtime/` の [`runtime.example.toml`](deploy/runtime/runtime.example.toml)、[`paw-unit-pids`](deploy/runtime/paw-unit-pids)、[`50-paw-llm-main.rules`](deploy/runtime/50-paw-llm-main.rules)。配備の手順と確認は [`docs/DEPLOYMENT_UPDATE.md`](../../docs/DEPLOYMENT_UPDATE.md) の「Runtime configuration」。

## HTTPS

[要件](../../REQUIREMENTS.md)どおり、Backend の Port を Public Internet へ直接公開しません。
TLS の終端は次のどちらかで行います。

1. Uvicorn が終端する: `PAW_TLS_CERTFILE` と `PAW_TLS_KEYFILE` を指定します。
2. Reverse Proxy（`tailscale serve`、Caddy など）が終端する: Backend は `127.0.0.1` だけで Listen します。

Loopback 以外の Address で TLS なしに起動しようとすると、`PAW_ALLOW_PLAINTEXT_HTTP=true` がない限り起動を拒否します。
証明書の発行と更新は Deployment の課題で、この Skeleton では扱いません。

`Host` Header は全 Request で検証し、許可していない値には 400（`invalid_host`）を返します（DNS Rebinding の対策）。
既定では Loopback の名前だけを許可します。**Reverse Proxy 経由で公開する場合は、公開 Host 名を `PAW_ALLOWED_HOSTS` に追加してください。**
Health Check が別の `Host`（Container の IP など）で Request する場合も、その値が必要です。

`Strict-Transport-Security` は、HTTPS で受けた Request（Uvicorn が TLS を終端している、または信頼した Proxy が `X-Forwarded-Proto: https` を渡している）にだけ付けます。
TLS を終端する Reverse Proxy の背後で Backend が HTTP を受ける場合は、Proxy 側で HSTS を送ってください。

## Web App の配信

[Decision 0044](../../docs/decisions/0044-web-app-serving-and-session.md)（Approved。推奨どおりに実装）により、Build 済みの [Web App](../web/README.md) は Backend が **API と同じ Origin** で配信します（`paw_backend/web.py` の `WebAppMiddleware`）。
Session Cookie（`__Host-`、`Secure`、`SameSite=Strict`）と Origin 検査（`OriginCheckMiddleware`）は同じ Origin を前提にしているため、Web App を別の Origin に置く構成（CORS）は取りません。

- `PAW_WEB_DIST_DIR` を設定したときだけ有効です。起動時に、絶対 Path で `index.html` を含む Directory であることを検査します。
- `/api` の外への `GET` / `HEAD` だけを扱い、それ以外（`/api/*`、状態を変える Method）は従来どおり API に渡します。
- Build の File があればその File、最後の Segment に `.` のない Path（`/settings/devices`、Pairing の `/pair` など Client 側の Route）は `index.html`、それ以外は API の JSON の 404 です。`.` で始まる Segment と、Directory の外へ出る Path（`..`、Symlink）は配信しません。
- Page 用の `Content-Security-Policy`（`default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'`）を付けます。API の Response の CSP（`default-src 'none'`）は変えません。その他の Security Header（`X-Frame-Options` など）は API と同じです。
- `index.html` などは `Cache-Control: no-cache`（毎回再検証）、Content Hash つきの `assets/` は 1 年の `immutable` です。

## API

Endpoint は `/api/v1` 以下です。OpenAPI Schema は `/api/v1/openapi.json` で取得できます（Swagger UI は配信しません）。

| Endpoint | 内容 |
| --- | --- |
| `GET /api/v1/health` | Liveness。DB を確認しない。常に `{"status": "ok"}` |
| `GET /api/v1/health/ready` | Readiness。DB へ `SELECT 1` を実行する |
| `GET /api/v1/events/stream` | Server-Sent Events（Session が必要） |
| `WebSocket /api/v1/events/ws` | WebSocket（Session が必要） |
| `/api/v1/notifications`、`/read`、`/{id}/dismiss` | 自分の通知の一覧・既読・非表示。[通知](#通知issue-188decision-0070approved) |
| `/api/v1/auth/*` | Login、Session、Password、Step-up、Owner の Token、認証 Policy（12 個の Endpoint）。[Login / Session / Password Policy](#login--session--password-policy) |
| `/api/v1/auth/passkeys/*` | Passkey の登録・認証（Step-up）・一覧・失効（6 個の Endpoint）。[Passkey / Step-up](#passkey--step-up) |
| `/api/v1/system/health/summary` | 全体の Severity と Codex / Claude の可否（全 User）。[System Health](#system-health--observability) |
| `/api/v1/system/health`、`/metrics/{name}`、`/events` | 全 Component の状態・時系列・Severity の変化（Owner / Admin） |
| `/api/v1/auth/invitations/*`、`/api/v1/auth/users/*`、`/api/v1/auth/pairing/*` | 招待、User の削除・復元、端末の Pairing（13 個の Endpoint。うち 3 個が公開）。[User Invite / Device Pairing / Lifecycle](#user-invite--device-pairing--lifecycle) |
| `/api/v1/admin/compute/full-gpu` | Kaggle / Full GPU Mode の状態・開始・終了（`GET` / `POST` / `DELETE`、`admin.compute.full_gpu`。Scheduler がない構成は 503）。[Application への組み込み](#application-への組み込みissue-165decision-0058approved) |
| `/api/v1/memory/*` | Memory 画面の Scope の木と件数・一覧（検索）・履歴・出典、編集と復元（`expected_version`、衝突は 409 `memory_version_conflict`）。入口は本人の Memory への `memory.read`。[Memory の HTTP API](#memory-の-http-apiissue-186decision-0068approved) |
| `/api/v1/memory/preferences/*` | Inferred Preference の候補と根拠・推奨 Scope、確認（`acknowledge_high_risk` なしの高リスクは 409）・保存しない・自由入力の構造化プレビュー。入口は本人の Memory への `memory.read`。[Inferred Preference の確認 Flow](#inferred-preference-の確認-flowissue-38paw-044decision-0081) |
| `/api/v1/usage`、`/api/v1/quotas/me`、`/api/v1/users/{id}/quotas*`、`/api/v1/admin/users` | 使用状況の集計、Quota の閲覧と変更（Passkey Step-up）、User の一覧。[使用状況と Quota の HTTP API](#使用状況と-quota-の-http-apiissue-187decision-0069approved) |
| `/api/v1/admin/connections*` | 共有の Codex / Claude の Connection の状態と、Secret Store の Credential の Handle の結び付け・差し替え（Compare-and-swap）・切断、Health の再確認（`admin.config.manage` + Passkey Step-up）。[Connection の Credential の HTTP API](#connection-の-credential-の-http-apiissue-277) |

Readiness は 200 または 503 で、Body の形は同じです。

```json
{"status": "unavailable", "checks": {"database": "unavailable"}}
```

`checks.database` は `ok`、`unavailable`、`not_configured` のいずれかです。
接続文字列、Host、認証情報は Response にも Log にも出しません。
Readiness の失敗時に Log へ残すのは例外の型名だけです。

エラーはすべて次の形式です。`code` は機械可読な固定値、`request_id` は `X-Request-ID` Header と同じ値です。

```json
{"error": {"code": "not_found", "message": "Not Found", "request_id": "..."}}
```

Validation Error は `details`（位置、Message、型）を加えますが、送信された値は返しません。
予期しない例外は Traceback を Log にだけ残し、Client には `internal_error` を返します。

全 HTTP Response に `X-Request-ID`（妥当な入力値は引き継ぎ、それ以外は新規に生成）と、
`X-Content-Type-Options`、`X-Frame-Options`、`Content-Security-Policy`、`Referrer-Policy` を付けます。
`Cache-Control: no-store` は既定値で、Endpoint が自分で設定した値（SSE の `no-cache`）は上書きしません。
`Strict-Transport-Security` の条件は上の「HTTPS」を参照してください。
CORS は有効にしていません。Web Client の配信 Origin が決まってから設定します。

## Event 経路

`paw_backend.events.EventBus` はプロセス内の Fan-out です。永続化と再送はなく、接続後に発行された Event だけを受け取ります。
Event は `system.connected`（接続直後に 1 回）、`system.heartbeat`（一定間隔）、`notification.changed`（[通知](#通知issue-188decision-0070approved)。内容を持たず「通知の一覧を読み直す」合図だけ）です。

**2 つの Endpoint は Session が必要です**（`notification.read`、全 Human Role。Issue #188、Decision 0070 Approved）。認証されていない接続は、枠を取る前に SSE が 401、WebSocket が Close Code 1008 になります。

- `notification.changed` は宛先（`EventAudience`: User の ID、またはその時点の Role が持つ System の Capability）の Stream にだけ届きます。宛先は送りません
- 開いている Stream は `PAW_EVENT_SESSION_CHECK_SECONDS`（既定 60 秒）ごとに Session を確かめ直します（Session の Idle の期限は延ばさない。開いた Stream は操作ではない）。Sign-out・失効・期限切れ・User の停止・DB の無応答で Stream は終わり（WebSocket は 1008）、Client は接続し直して認証を受け直します。Role の変更は、次の確認から宛先の判定に効きます
- `Host` の検証（全 Endpoint）
- WebSocket の `Origin` 検査: Browser は WebSocket に CORS を適用しないため、Server 側で検査します。
  `Origin` が Request 自身の `Host` と同じ、または `PAW_ALLOWED_ORIGINS` にある場合だけ受け付けます。
  それ以外の Browser からの接続は Handshake で拒否します（Close Code 1008）。`Origin` を送らない Client（CLI、Script）は対象外です。
- 同時接続数の上限（`PAW_EVENT_MAX_SUBSCRIBERS`）と、遅い Client の古い Event の破棄
  - 空き枠の確認と確保は 1 つの同期処理（`EventBus.reserve()`）で行います。最後の 1 枠を同時に争っても、Stream になるのは 1 件だけです。
  - 負けた接続は、Response の Header を送る前に SSE が 503（`event_capacity_reached`）、WebSocket が Close Code 1013 になります。
  - 枠は、Stream の終了、切断（Stream の開始前を含む）、エラー、キャンセルのどの場合も必ず解放されます。

## 通知（Issue #188、Decision 0070、Approved）

`paw_backend/notifications`（Table は Migration `0188` の `notifications` と `notification_receipts`）。通知は Code と数値だけ（`kind`・`params`・`severity`・`category`・集約の `key`）を持ち、文は Web App が作ります。宛先は 1 人の User（`recipient_user_id`）か、System の Capability（`audience_capability`）を持つ人で、後者は**読む時点の Role** で決めます（降格した Admin にはすぐ見えなくなる）。既読・非表示は User ごとの `notification_receipts` に残り、端末をまたいで保たれます。

| Endpoint | Capability | 内容 |
| --- | --- | --- |
| `GET /api/v1/notifications?limit=` | `notification.read`（読み取り専用・委任不可） | 非表示にしていない通知の新しい順（既定 100、最大 200）と、未読の総数 |
| `POST /api/v1/notifications/read` | `notification.manage`（委任不可） | `{"ids": [...]}`（最大 200）か `{"all": true}` を既読にする。見えない ID は無視 |
| `POST /api/v1/notifications/{id}/dismiss` | 同上 | その通知と、同じ `key` のそれ以前の通知（一覧の 1 項目）を非表示にする。より新しい通知が来れば再び出る。見えない ID は 404 |

既読・非表示にすると、その User の他の Stream に `notification.changed` を送ります。DB がない構成と DB が応答しないときは 503 です。

**最初の通知元は System Health です**（[#52](#system-health--observability)）。Severity の変化を `health_events` に書く同じ Transaction で、`system_health.component_changed`（Key は `system_health:<component>`、宛先は `admin.system_health.view` = Owner / Admin）を足し、Commit 後に `notification.changed` を送ります。Component の最初の Event が `info` のとき（起動直後）は通知しません。通知は作成から 90 日で、System Health の Roll-up と一緒に消します。User の削除（Erasure）は、その User 宛ての通知と既読・非表示の記録を消します。

まだないもの（後続）: Task の `needs_human` と失敗、Tool の承認の HTTP の経路と通知、承認待ちの端末の通知の保存、Project の Member 宛て、通知ルール（設定）。

## Database と Migration

Engine は最初に使うときに作られ、その時点でも接続はしません。
Engine（Pool の Engine と `run_abortable` の Engine）は `hide_parameters=True` で作ります。SQLAlchemy のエラーの文言に Bind した値（Message、Secret など）を載せないためです（`tests/test_database.py`、`tests/test_database_run_abortable.py`）。PostgreSQL 自身のエラー（`DETAIL` の行の引用など）は隠れないので、利用者の本文を書く Service は、エラーを自分の型に変えて元のエラーを切り離します（Memory Journal は `JournalDatabaseError`）。
そのため PostgreSQL が停止していても Process は起動し、Liveness に応答します。
Readiness は Pool を使わず、専用の接続で `SELECT 1` を実行し、`PAW_DATABASE_TIMEOUT_SECONDS` で必ず応答します。
`/api/v1/health/ready` は到達できる誰でも呼べるため、開く接続数を制限しています。
同時の呼び出しは 1 つの Probe を共有し（Single Flight）、結果は `PAW_DATABASE_READINESS_CACHE_SECONDS` の間再利用します。
そのため Readiness が開く接続は、最大でこの間隔ごとに 1 つです。応答しない Server への再確認も、前の Probe が Timeout した後です。
呼び出し元の Request が途中で切れても、共有している Probe は他の呼び出しのために続きます。
URL の Query（`connect_timeout`、`application_name` など）はそのまま使い、Probe 自身の指定（`connect_timeout`、`autocommit`）が優先されます。
Timeout した Probe は、Query の取消（psycopg が Server の確認を待つ、最大約 10 秒）を行わず、接続の Socket を閉じて即座に失敗させます。
libpq 17 未満（`psycopg[c]` とシステムの libpq など）では、取消が Thread で実行され、`asyncio.run` の終了が長時間止まるためです。
`Database.dispose()`（Application の終了時）は、実行中の Probe を同じ方法で止め、`PAW_SHUTDOWN_TIMEOUT_SECONDS` の範囲で完了を待ちます。
同じ仕組みの中断できる接続が、ほかに 2 つあります。1 文を実行する `fetch_abortable` / `execute_abortable`（起動時の診断、Audit の書き込み、承認の取り消し）と、複数の文を 1 Transaction で実行する `run_abortable`（Research Scratch の Purge、[PAW-050](#janitor期限切れの削除)）です。どちらも Pool を使わず、呼び出し元の Cancel と `dispose()` で接続の Socket を閉じます。`run_abortable` は Session を渡す Callback を受け取り、正常に戻れば Commit、例外なら Rollback します。接続の同時数は、どちらも `database_pool_size` までです。Slot は Transaction の Task が終わるまで持ち続け（呼び出し元が戻った時点では返しません）、Cancel された呼び出し元が置いていった Task がまだ動いている間に、次の呼び出しが接続を開くことはありません（`tests/test_database_run_abortable_slot.py`）。
どちらも同時に開く接続は `PAW_DATABASE_POOL_SIZE` までで、空きがなければ待ちますが、**この空き待ちも中断できる処理の一部**です。待っている呼び出しを Cancel すると待ちがその場で終わり（空きは取りも返しもしません）、`dispose()` は待っている呼び出しを全て `DatabaseDisposedError` で失敗させます（何も実行していません）。`dispose()` の実行中に始まった呼び出しも同じ例外で拒否します。実行中の呼び出しが空きを返した直後に待っていた呼び出しが動き出して、`dispose()` が止める対象を数えた後で Transaction を始めたり、破棄した後の Engine を作り直したりすることはありません（独立 Review の指摘）。`dispose()` が戻った後は、Engine を最初の使用時に作り直すので、再び使えます。空きの管理は `paw_backend/db.py` の小さな `_Slots`（`asyncio.BoundedSemaphore` と同じく先着順で、Cancel された待ちが空きを失わず、返しすぎを拒否する。待っている呼び出しを一度に失敗させられる）です。
今後 Session を使う Endpoint を追加する場合、終了時に実行中だった Query の取消は psycopg の取消経路に入ります。
その経路が終了を遅らせないことは、その Issue で確認してください。
`Database.session()` と `paw_backend.api.deps.get_session` が Session を提供します。

Alembic は `PAW_MIGRATION_DATABASE_URL`（設定されていれば）または `PAW_DATABASE_URL` から接続先を読み、`alembic.ini` には DB URL を書きません。
Schema を変更する Role と Application が使う Role は分けてください（[Audit](#追記専用について保証すること・しないこと)）。
どのディレクトリからでも実行できます。

```bash
alembic -c apps/backend/alembic.ini upgrade head          # 適用
alembic -c apps/backend/alembic.ini upgrade head --sql    # SQL の出力のみ（DB 接続は不要）
alembic -c apps/backend/alembic.ini revision -m "説明"    # 新しい Revision
```

## Agent Task Lifecycle

PAW-032 で実装しました。`paw_backend/tasks/` は Task の状態遷移（`domain.py`、DB なしの純粋な規則）と、その永続化（`models.py`、`service.py`、Migration `0032`）です。
**HTTP の Endpoint はありません。** 認証と RBAC（PAW-022 / PAW-025）が先に必要なためです。
`TaskService` は認可を行いません。Endpoint を作る側が、権限を確認してから認証済み User を `Actor` として渡します。
Queue、Budget、Loop 検知（PAW-033、[別の節](#task-queue--budget--loop-検知)）と DAG Orchestration（PAW-034）は、この節の対象外です。
**Task の Working Set（Repo の集合と `referenced` / `working` / `target` の役割、Repo ごとの worktree / Review / PR の状態）は、Issue [#85](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/85) で、[Decision 0030](../../docs/decisions/0030-task-working-set-model.md) が示す形で持ちます**（[下の節](#working-setissue-85)。PAW-032 には含めないことを [Decision 0014](../../docs/decisions/0014-task-working-set-persistence.md) で決めていました）。
Single-Repo Task も、Working Set に `target` が 1 つだけある Task として同じ表に保存します（`task_attempts` は試行そのものだけを持ち、Repo ごとの状態は `task_attempt_repositories` です）。

### 状態

| 状態 | 意味 |
| --- | --- |
| `queued` | 実行待ち |
| `running` | 実行中 |
| `waiting` | 判断・承認・Resource の待ち。理由は `wait_reason`（`user` / `approval` / `resource`）で、`waiting` のときだけ値を持つ（DB の CHECK 制約） |
| `paused` | 安全な区切りで停止中 |
| `evaluating` | Test / Evaluator / Review 中 |
| `completed` | 完了（何も受け付けない） |
| `failed` | 実行不能または評価失敗 |
| `cancelled` | User または Policy により中止 |

### Command と遷移

Command は、Operator の 6 操作（Pause / Resume / Cancel / Retry / Restart / Stop Now）と、Orchestrator・Worker・Policy が進行を報告する Event（Start / Wait / Unblock / Begin evaluation / Complete / Fail）です。
遷移表は `domain.TRANSITIONS` の 1 か所にあり、表にない組み合わせは `IllegalTransitionError` になります。

| 状態 | 受け付ける Command（遷移先） |
| --- | --- |
| `queued` | start（running）、fail（failed）、cancel（cancelled） |
| `running` | wait（waiting）、begin_evaluation（evaluating）、fail（failed）、pause（paused）、cancel（cancelled）、stop_now（cancelled） |
| `waiting` | unblock（running）、fail（failed）、cancel（cancelled）、stop_now（cancelled） |
| `paused` | resume（running）、cancel（cancelled） |
| `evaluating` | complete（completed）、fail（failed）、cancel（cancelled）、stop_now（cancelled） |
| `completed` | なし |
| `failed` | retry（queued）、restart（queued） |
| `cancelled` | restart（queued） |

Operator の 6 操作は次のように解釈しています（[要件](../../REQUIREMENTS.md)の「Task pause / cancel / retry / restart」）。

- **Pause / Resume**: Pause は実行中の Task だけが対象で、現在の安全な区切りでの停止です。Step は Backend が閉じず、Worker が区切りで `finish_step` を呼びます。Resume は `paused` から `running` へ戻します。
- **Cancel（graceful）**: Task を終了します。branch / worktree / 途中成果は保持します（削除は別の操作）。実行中の Step は Worker が自分で閉じます（`finish_step`）。Worker が来ないまま Restart されたときは、Restart が旧試行の Step を `interrupted` にします。
- **Stop Now（immediate）**: 緊急停止です。Cancel と同じ `cancelled` になりますが、実行中の Step を即座に `interrupted` にし、停止理由と中断した Step を Task Log と履歴 Event へ残します。**`reason` は必須**です（[要件](../../REQUIREMENTS.md)の「停止理由と実行中だったstepをAudit / Task logへ残す」を満たすためで、他の Command では任意です）。`reason` がない（`None`）、空または空白だけ、文字列でない、長さの上限（500 文字）を超える、NUL / Surrogate を含む場合は、Task の状態を見る前に、何も書き込まずに `InvalidCommandArgumentError` で拒否します（エラー文に値は含めません）。受け付けた Stop Now は必ず、履歴 Event の `reason` と Task Log の行の両方に理由を残します。Log の行は `Stop Now: interrupted step '<Step 名>' (reason: <理由>)` です。Step が既に終わっていた場合（Worker が先に閉じた場合を含む）は何も中断していないため、Step 名を記録せず、Log は `Stop Now: no step was running (reason: <理由>)` とします（Fail も、自分が終わらせた Step だけを Event に記録します）。実行中に何かが動きうる状態（running / waiting / evaluating）だけが対象で、queued と paused には Cancel を使います。成果物は削除しません。
  Cancel と Stop Now の違いは Event の Command（`TaskEvent.interruption` が `graceful` / `immediate`）で判別できます。
- **Retry**: `failed` の Task を、失敗した Step から同じ試行（同じ branch / worktree / Log）で再実行します。`queued` へ戻り、`retry_count` を 1 増やし、Agent / Model を切り替えられます（履歴 Event の `detail` に旧値と新値を残す）。
- **Restart**: `failed` または `cancelled` の Task を、Working Set の各 Repo の `starting_commit` と Task `input` から最初からやり直します。試行番号（`attempt`）を 1 増やし、Working Set の Repo ごとに、新しい branch / worktree / Review / PR の状態を持つ空の行を作ります（Working Set そのものは変わりません）。旧試行は `task_attempts` / `task_attempt_repositories` と Step・Log に残り、`TaskSnapshot.previous_attempts` から見えます。

### 永続化

| Table | 内容 |
| --- | --- |
| `tasks` | 現在の状態、`wait_reason`、`version`、試行番号、`retry_count`、Agent / Model、`input`（Restart の基準）。Index `ix_tasks_project_id_state`（`project_id`、`state`。Revision `0083`、Issue #83）が、Project ごとの Task の一覧を受け持つ |
| `task_attempts` | 試行（番号と作成時刻）。Repo ごとの状態は `task_attempt_repositories` |
| `task_repositories` | Working Set（Revision `0085`）。Repo、役割、その Repo の `starting_commit`、追加した（最後に役割を変えた）Actor と時刻、Working Set から外れた時刻（`removed_at`）。行は消さない |
| `task_attempt_repositories` | 試行と Repo ごとの branch / worktree / head commit、Review 状態、Evaluator 結果、PR の番号・URL・状態、試行中に持った最も強い役割（`strongest_role`）、試行中に書き込みが許可されたか（`modified`） |
| `task_steps` | Step の実行記録。試行内で最新の行が current step。試行内で `running` は高々 1 つ（Partial Unique Index） |
| `task_tool_invocations` | Step が呼んだ Tool の実行状態（下記）。ID、Tool 名、状態（`started` / `succeeded` / `failed` / `interrupted`）、開始・終了時刻だけを持つ。`started` の行だけの Partial Index（`step_id`）と、終了済みの行だけの Partial Index（`step_id`、開始の新しい順、`id` の新しい順）がある |
| `task_logs` | 試行ごとの Log（`debug` / `info` / `warning` / `error`）。行は書いた Run（`attempt` と `retry_count`）を持つ。Index は `(task_id, attempt, seq DESC)`（下記の `restore`） |
| `task_events` | Append-only の履歴。全遷移について、Command、遷移前後の状態、`wait_reason`、Actor（`user` / `system` / `policy` と User の UUID）、理由、その時点の Step 名、`task_version`、Event 後の Run（`attempt` と `retry_count`。Start では Worker の Run） |

- `project_id`、`created_by`、`actor_id` は UUID だけを持ち、外部キーはありません。`projects`（PAW-026、Revision `0026`）と `users`（PAW-021、Revision `0021`）は、この Schema の Revision より後にできた Table です（外部キーを付ける後の Revision の手順は「[Project CRUD / Membership / Lifecycle](#project-crud--membership--lifecycle)」の「他の領域との関係」にあります）。
- **引数の検証（`TaskService` のすべての Public メソッド）**: すべての引数を、DB を使う前（Session を開く前）に検査し、型や値が誤っていれば固定文言の `InvalidCommandArgumentError` で拒否します（エラー文に値は含めません）。`AttributeError`、`TypeError`、SQLAlchemy の `StatementError`、`DBAPIError` として漏れることも、黙って成功することもありません（以前は、偽と評価される `invocation_id`（`""` や `0`）が黙って新しい ID に置き換わっていました）。
  - **ID**（`task_id`、`project_id`、`created_by`、`invocation_id`）は `uuid.UUID` です。**文字列の UUID は解釈せずに拒否します**（簡単さを優先した判断です。ID は Event や Snapshot が返す `uuid.UUID` をそのまま使います）。`invocation_id` は `None`（自動採番）か UUID です。`step_id` は 1 から 9223372036854775807（`BIGINT` の識別列で、1 から始まる）の `int` です。
  - **Enum**（`command`、`wait_reason`、Step / Tool 呼び出しの `status`、Log の `level`、Review の状態、Evaluator の結果、PR の状態）は、Member か、その直列化した値（ちょうど `str` 型。`"stop_now"` など）を受け付け、以降は Member に揃えて使います。`str` の派生、別の Enum の Member（同じ文字列でも）、bytes、数値、`None`（必須のもの）、未知の値は拒否します。`Actor(kind, id)` も同じ規則で、`kind` は Member かその値、`id` は `uuid.UUID`（User だけが持つ）です。`finish_step` / `finish_tool_invocation` の `status` は、終了を表す値だけを受け付けます。`plan_transition` も、`wait_reason` が `WaitReason` でも値でもなければ、状態に関係なく拒否します。
  - **整数**（`expected_version`、`log_limit`、`after_seq`、`limit`、PR の番号）は `int` で、`bool` ではありません。`expected_version` は `None` か 1 から 2147483647 です（Task の `version` は 1 から始まるため、0 は「どの Task の version でもない値」として拒否します）。`log_limit` は 0 から 1000、`after_seq` は 0 から 9223372036854775807、`limit` は 1 から 5000、PR の番号は 1 から 2147483647 です。
  - **オブジェクト**: `actor` は `Actor`、`run` は `TaskRun`、`worktree` / `review` / `pull_request` は `WorktreeState` / `ReviewState` / `PullRequestInfo`（省略時は `None`）で、そのフィールドも上の規則で検査します。PR は URL が必須です。branch / path / head commit / PR の URL は、`str` でない値、空・空白だけの値も拒否します（worktree のフィールドの `None` は「未設定」）。名前や `title`、`reason` も空・空白だけは拒否します。Log の `message` は、Worker が出力の空行をそのまま転送することがあるため空文字列を許します（`str` であることだけを要求します）。
  - **DB を読んでから判断する規則が 1 つだけあります**: `execute` の `wait_reason` が Command に合わない場合（Wait に無い、Wait 以外にある）は、不正な遷移（`IllegalTransitionError`）を先に報告する Domain の規則（`test_illegal_transition_is_reported_before_a_bad_argument`）のため、Task を読んだ後に同じ `InvalidCommandArgumentError` で拒否します。何も書き込みません。`wait_reason` の型と値そのものは、Transaction を開く前に検査します。
  - `tests/test_task_argument_validation.py` が、Method × 引数 × 誤った値（`None`、型違い、`int` の代わりの `bool`、bytes、空文字列、未知の Enum 値、`object()`、範囲外の数など）の表で確認します。各値で、型付きエラーであること、エラー文に値が含まれないこと、SQL が 1 文も送られず Session も開かれないこと、Task 関連の全 Table の行が変わらないことを検査します。すべての Public メソッドとすべての引数が表に載っていることも Test しています。
- **文字列入力の検証**: `TaskService` が受け取る文字列（`title`、Working Set の各 Repo の `starting_commit`、`agent`、`model`、`reason`（Stop Now では必須）、Step 名、Tool 名、Log の `message`、`update_attempt` の branch / path / head commit / PR の URL）は、NUL（`\u0000`）と Surrogate 文字（不正な Unicode）を含むと `InvalidCommandArgumentError` で拒否します（エラー文に値は含めません）。PostgreSQL の text 列は NUL を保持できず、Surrogate は UTF-8 にできないため、そのままでは書き込み時に DB / 符号化のエラーが漏れます。Log の `message` は、長さの上限で切り捨てる前の全体を検査します。`update_attempt` は、branch（255 文字）、path（1024 文字）、head commit（64 文字）、PR の URL（2048 文字）を、Model の列の長さ（1 か所の定義）で検査して、超えると同じ `InvalidCommandArgumentError` で拒否します（文字数で数えます。空・空白だけの値と `str` でない値も拒否します）。PR の番号は 1 から 2147483647（`INTEGER` 列の最大値）の整数だけを受け付けます（`bool`、`float`、文字列は拒否します）。下限の 1 は、PR の番号が正であることに基づく私の判断で、要件が定める値ではありません。
- **Task `input` の検証**（`TaskService.create_task`）: `input` は JSON Object で、`json.loads` が返す型（`dict`〔キーは `str`〕、`list`、`str`、`int`、`float`、`bool`、`None`）だけを受け付けます。整数キーや `tuple` などを黙って変換して保存することはしません。次のものは、DB へ書く前に `InvalidCommandArgumentError` で拒否します（エラー文に値は含めません）。
  - `NaN` / `Infinity` / `-Infinity`（PostgreSQL の JSONB は保持できず、書き込み時に DB のエラーになります）、NUL（`\u0000`）を含む文字列やキー、Surrogate 文字（不正な Unicode）を含む文字列やキー
  - 入れ子が `MAX_INPUT_DEPTH`（32 段。最上位の Object を 1 段と数え、Object と List の両方が段になります）を超えるもの、循環参照
  - JSON にした長さが `MAX_INPUT_BYTES`（256 KiB）を超えるもの。エンコードする前に、値が現れるたびにエンコードされる長さを積み上げる予算で検査するため、同じ値や List を何度も共有して展開すると巨大になる構造も、エンコードや DB への送信に至る前に拒否します。整数は 10 進の桁数（負数は符号も）、`float` は `repr` の長さ、`true` / `false` / `null` は 4 / 5 / 4 文字を、出現のたびに積み上げます（1 つの巨大な整数を何万回も参照する入力が、エンコードで数百 MB になることを防ぎます）。文字列は文字数（エンコードは最大 12 倍）、Object と List は括弧だけを積み上げ、区切りは積み上げないため、積み上げ量がエンコード後の長さを超えることはなく、エンコード後の長さの検査が最終的な判定です。
  - 桁数が `MAX_INPUT_INTEGER_DIGITS`（131072 桁）を超える整数。PostgreSQL の JSONB は数値を `numeric` で保持し、`numeric` は小数点より上に 131072 桁までしか持てないため（超えると `value overflows numeric format`）、その値です（実際の PostgreSQL で 131072 桁は保存でき、131073 桁は拒否されることを Test で確認しています）。Python が整数と文字列を相互に変換する桁数の上限（`sys.get_int_max_str_digits()`。既定は 4300）が設定されていて、これがより小さい場合は、その桁数が上限になります（`json.dumps` がそれを超える整数のエンコードを拒否するためです）。桁数の多い整数は、ビット長だけで判定して拒否し、巨大な整数を文字列に変換することはありません。
  検査と保存する Copy は、呼び出し元の Object を **1 回だけ走査する同じ処理**で作ります（`_JsonInputCheck.check_object` が検査しながら Copy を返し、エンコードと保存はその Copy だけを使います）。別の Thread が検査の後に呼び出し元の Object を書き換えても（`list` を `tuple` や整数キーの `dict`、巨大な値に置き換えるなど）、検査していない値が保存されたり、上限を超えた量の処理をエンコードが行ったりすることはありません。走査の途中で `dict` の大きさが変わった場合も、`RuntimeError` ではなく `InvalidCommandArgumentError` で拒否します（`tests/test_task_input_snapshot.py`）。
  `MAX_INPUT_DEPTH`、`MAX_INPUT_BYTES`、`MAX_INPUT_INTEGER_DIGITS` は `paw_backend/tasks/service.py` の定数で、`MAX_INPUT_DEPTH` と `MAX_INPUT_BYTES` は要件が定める値ではなく暫定の上限、`MAX_INPUT_INTEGER_DIGITS` は PostgreSQL の限界です。JSONB は数値を正規化するため、`-0.0` は `0.0`、`1e300` は整数として読み戻されます（値の意味は変わりません）。
- `task_events` は DB の Trigger が UPDATE と DELETE を拒否します。Application からも履歴は書き換えられません。
- **Application の Role の権限**（Role を分ける構成、`PAW_APP_DATABASE_ROLE`）: Migration `0032` は、すべての Table に [`grant_app_privileges`](#migration-は-application-の-role-に権限を与えるcontributor-向けの規則) で `TaskService` が必要とする最小の権限だけを与えます。DELETE はどこにも与えません（`PUBLIC` の権限は外します）。

  | Table | Application の Role の権限 |
  | --- | --- |
  | `task_events`、`task_logs` | SELECT、INSERT だけ（履歴と Log は追記のみ。UPDATE / DELETE / TRUNCATE は `permission denied`） |
  | `tasks` | SELECT、INSERT、UPDATE は `state`、`wait_reason`、`agent`、`model`、`attempt`、`retry_count`、`version`、`updated_at` の列だけ（`project_id`、`created_by`、`title`、`input` は変更できない） |
  | `task_attempts` | SELECT、INSERT だけ（Revision `0085` から。Repo ごとの状態は下の表） |
  | `task_repositories` | SELECT、INSERT、UPDATE は `role`、`starting_commit`、`added_by_kind`、`added_by`、`added_at`、`updated_at`、`removed_at` の列だけ（Task と Repo は変更できない。DELETE なし） |
  | `task_attempt_repositories` | SELECT、INSERT、UPDATE は `branch`、`worktree_path`、`head_commit`、`review_status`、`evaluation_result`、`pr_number`、`pr_url`、`pr_state`、`strongest_role`、`modified`、`updated_at` の列だけ |
  | `task_steps`、`task_tool_invocations` | SELECT、INSERT、UPDATE は `status`、`finished_at` の列だけ（Step 名や Tool 名は変更できない） |

  行の Lock（`SELECT ... FOR NO KEY UPDATE`）には UPDATE 権限が要るため、Lock する Table は列単位の UPDATE を持ちます。主キーは UUID か Identity で、Sequence の権限は要りません。
  `tests/test_task_grants.py` が、Migration を実際にこの構成で実行し、Superuser でない Role で `TaskService` の Test（状態遷移の全組み合わせ、Step、Tool、Log、Restore など）を実行します。あわせて、この表と Role の権限が一致すること、履歴の書き換えと削除、Task の識別情報の変更、Schema の変更が拒否されることを確認します。
- 列挙値は Text と CHECK 制約で保持します。Migration に値の一覧を直接書くため、値を増やすときは新しい Revision を追加してください。

### 同時実行と復元

- 状態を変える Command は 1 Transaction です。Command と、Step / Tool / 試行状態を書く操作は、どれも最初に Task 行の Lock（`SELECT ... FOR NO KEY UPDATE`）を取り、それから状態や最新の Step を読みます。同じ Task への書き込みは 1 つずつ実行されるため、次のことが保証されます。
  - Stop Now / Fail は、並行する `begin_step` が Commit しようとしている Step を見落としません（Lock を待ち、Commit 後の Step を中断・失敗にします）。
  - Task が終了した後に Step や Tool の呼び出しを開始できません。`begin_step` は Lock を取った後に状態を読み直します。
  - `complete` は、Step が実行中の間は `TaskStepError` になります（Step が残ったまま Completed になりません）。
  - 例外は graceful な Cancel です。Cancel の時点で既に実行中だった Step は、Worker が `finish_step` で閉じるまで `running` のままです。Cancel の後に新しい Step を始めることはできません。
  `tasks.version` を使った `UPDATE ... WHERE version = <読んだ値>` は、これに加えた安全策です。
  呼び出し側が以前に見た Version を `expected_version` に渡すと、古い判断は Lock を待った後でも `TaskConflictError` で拒否されます。`expected_version` を渡さない Command は、待った後の最新の状態で判定されます。
- **Run（試行と Retry 回数）**: Worker の記録は、担当する **Run**（`TaskRun(attempt, retry_count)`）を明示します。`attempt` は Restart が 1 増やし、`retry_count` は Retry が 1 増やします。どちらも増えるだけで、失敗または中止した Task の再開は必ずどちらか一方を変えるため、2 つの Run が等しいのは同じ Run のときだけです。Retry は**同じ試行**を再実行する（試行番号は変わらない）ので、試行番号だけでは、失敗した Run の Worker と Retry が始めた Run の Worker を区別できません。`TaskRun`（`paw_backend.tasks.TaskRun`）は Tool Broker（PAW-031）が承認を結びつける Run と**同じクラス**です（Broker に別の `TaskRun` はありません。`paw_backend.tools.TaskRun` はこれの再 Export です）。
  Worker は、自分を開始した Start の `TaskEvent.run`（`task_events` に `attempt` と `retry_count` がある）から Run を受け取ります。`TaskSnapshot.run` も同じ値です。
  - Run を明示する書き込み（**現在の Run でなければ何も書かずに拒否**）: `begin_step(task_id, name, run=...)`、`add_log(task_id, message, run=...)`、`update_attempt(task_id, run=..., repository_id=..., worktree=... / review=... / pull_request=...)`。Restart が新しい試行を始めた後の旧試行の Worker は `StaleAttemptError`（`stale_attempt`）、Retry が新しい Run を始めた後の（同じ試行の）失敗した Run の Worker は `StaleRunError`（`stale_run`）になります。`StaleAttemptError` は `StaleRunError` の派生で、「自分は置き換えられたか」だけを知りたい Worker は `StaleRunError` を捕まえれば両方を扱えます。試行番号を先に、次に Retry 回数を比べます。`run` が `TaskRun` でない値（試行番号だけの整数など）は、DB に触れる前に `InvalidCommandArgumentError` です（古い `attempt=` の引数はなくなりました）。
    - `update_attempt` と `begin_step` は Task 行の Lock を取った後に Run を比べます。Retry と競合しても、先に Commit された Retry の後の古い Worker が新しい Run の worktree / Review / Evaluator 結果 / PR の状態を上書きしたり、新しい Run の Step として始めたりすることはできません（Test は、Retry を Lock の先頭に並べて、古い Worker の書き込みがその後ろで拒否されることを確認します）。
    - `add_log` は Lock を取らないため（Log の書き込みを Task の状態変更と直列にしないため）、Retry と同時に Commit される行があり得ます。そこで行は、Task の現在の Run ではなく**書いた Worker の Run**を持ちます（`task_logs.retry_count`、`LogEntry.retry_count` / `LogEntry.run`）。Retry は同じ試行の Log を続けるので `restore` の `recent_logs` には前の Run の行も出ますが、どの Run の行かは区別できます（Restart との競合で行が試行番号を保つのと同じ考え方です）。Service が自分で書く Stop Now の行は、その時点の Task の Run を持ちます。
  - Run を明示しない書き込み: `finish_step` は Step の ID、`begin_tool_invocation` は実行中の Step の ID、`finish_tool_invocation` は Tool の ID で対象を指定します。これらは ID だけで Run を区別できます。Retry は Fail の後にしか起きず、Fail は実行中の Step を終わらせ、その Step の `started` の Tool も `interrupted` にするため、前の Run が残した Step や Tool は、Retry 後の Run では `running` / `started` ではありません。前の Run の Worker が後から `finish_step` や Tool の呼び出しをすると `TaskStepError` になり、新しい Run の Step や Tool は変わりません（Test で確認しています）。Restart の場合は、これらも `StaleAttemptError` です。
  - この Run の扱いは、要件に定めのない製品上の方針ではなく、既存の Restart の保証（`StaleAttemptError`）を Retry へ広げた実装の詳細なので、Decision には上げていません（`docs/decisions/0014-task-working-set-persistence.md` は Working Set の永続化についてで、関係しません）。
- **Tool の実行状態**: 要件の「Tool execution state」のうち、Backend が再接続後に再開または中断を判断するのに必要な最小の記録だけを持ちます。
  `begin_tool_invocation` / `finish_tool_invocation` が Tool の ID（Tool Broker が UUID を渡すこともできる）、Tool 名、状態、時刻を記録し、`restore` は現在の Step の Tool を `TaskSnapshot.tool_invocations`（開始が古い順）で返します。`started` のままの Tool は、後から何件開始・終了しても**すべて**返します（Backend が再開または中断を判断できなくなる取りこぼしを避けるため）。終了済みの Tool だけは直近 100 件に絞ります。返す件数が呼び出し側の操作で際限なく増えないよう、1 つの Step で同時に `started` にできる Tool は 1000 件（`MAX_ACTIVE_TOOL_INVOCATIONS`。**暫定の値で、人間の確認待ちです**。下の「人間の判断が必要な点」）までで、1001 件目の `begin_tool_invocation` は `TaskStepError` になります（どれかが終了すると、また開始できます）。
  `started` の Tool を尋ねる 3 つの問い合わせ（`begin_tool_invocation` の同時数の確認、`restore` が返す `started` の Tool、Step の終了時に行う `interrupted` への更新）は、Step の終了済みの Tool の履歴全体を読みません。`status = 'started'` の行だけの Partial Index `ix_task_tool_invocations_started`（`step_id`）を使うためです。履歴が長い Step でも、Tool を開始するたびの作業量が、その Step の Tool の総数ではなく同時に `started` の数だけで決まります。`started` は Bind Parameter ではなく SQL の文面へ書きます（`_tool_call_started()`）。Parameter にすると、Driver が何度も実行する文を Prepare して PostgreSQL が Plan を使い回す場合に、Partial Index の条件を満たすと判断できず、Index を使えなくなるためです（Test は Plan を使い回す設定でも Index を使うことを確認します）。
  `restore` が返す終了済みの Tool の問い合わせ（開始の新しい順、`id` の新しい順に 100 件）にも、専用の Partial Index `ix_task_tool_invocations_finished`（`WHERE status <> 'started'`、列は `step_id`、`started_at DESC`、`id DESC`）があります。PostgreSQL はこの Index を並び順のまま読み、100 件で読み取りを止めるため、再接続のたびの作業量が、その Step が積み上げた終了済みの Tool の総数に比例しません（全行を読んで並べ替えることも、`started` の行を読み飛ばすこともしません）。`status <> 'started'` も SQL の文面へ書きます（上と同じ理由です）。Test は、終了済みの Tool が 2 万件ある Step で、Plan を使い回す設定（`force_generic_plan`）でも値ごとに立てる Plan（`force_custom_plan`）でも、Seq Scan と並べ替えがなく、この Index が 100 行だけを読むことを確認します。
  **引数と出力は保存しません。** 権限判定、承認、引数と結果の扱いは Tool Broker（PAW-031）の責務です。Step が終わる（Stop Now / Fail / Restart / `finish_step`）と、`started` のままの Tool は `interrupted` になります。
- `TaskService.restore(task_id)` は DB だけから Snapshot（状態、current step、直近の Log、worktree / review / PR の状態、直近の Event）を作ります。1 つの Repeatable Read Transaction で読むため、同じ時点の値です。
  状態は Process のメモリに持たないので、Client が切断しても、Backend が再起動しても、別の Process が同じ値を返します。
  `restore` の Log の問い合わせ（現在の試行の行を `seq` の新しい順に `log_limit` 件まで）は、Index `ix_task_logs_task_id_attempt_seq`（`task_id`、`attempt`、`seq DESC`）が受け持ちます。PostgreSQL は現在の試行の位置へ直接移り、その行だけを並び順のまま読んで件数で止まるため、Restart で前の試行の Log が何万行残っていても、再接続のたびの作業量は返す行数で決まります（以前の `(task_id, seq)` の Index では、新しい方から前の試行の行を読んで捨てながら遡っていました）。`(task_id, seq)` の Index は残していません。Log を試行をまたいで読む問い合わせが今はなく、外部キー `task_id` の確認には新しい Index の先頭の列が使えるためです。書き込みの多い Table なので Index を 1 つ減らします。Log を試行をまたいで読む機能を足すときは、その問い合わせに合う Index を、そのときに足してください。`restore` の他の問い合わせは、すでに専用の Index があります（現在の Step は `UNIQUE (task_id, attempt, sequence)`、直近の Event は `(task_id, seq)`、試行の一覧は `UNIQUE (task_id, number)`）。Test は、前の試行の Log と Step が 2 万件ずつ、他の Task の Log と Event が合わせて数万件ある Task で、Plan を使い回す設定（`force_generic_plan`）でも値ごとに立てる Plan（`force_custom_plan`）でも、Seq Scan と並べ替えがなく、Log は現在の試行の行（3 行と 0 行）だけ、現在の Step と直近の Event は 1 行だけを読むことを確認します。
- `TaskService(database, listeners=[...])` の Listener は Commit 後に、書き込まれた `TaskEvent` を受け取ります。Audit（PAW-025）の接続点です。Listener の失敗は Command を失敗させず、例外の型名だけを Log に残します。
  取りこぼしを避けたい Consumer は `task_events` を `seq` で読んでください（`TaskService.history(task_id, after_seq=...)`）。
- 実行中 Task の Runtime 状態（実行中 Process など）の復旧は、要件どおり V1 では保証しません。`tool_invocations` が `started` のままの Task は、Backend が再開または中断を判断するための記録で、Process が生きている保証ではありません。

**人間の判断が必要な点（暫定の上限）。** 次の上限は、要件が定める値ではなく、この実装が置いた**暫定の値**です。人間が確認するまで、既定として承認済みとはみなしません。値は `paw_backend/tasks/service.py` の定数で、変えても Schema は変わりません。

- `MAX_ACTIVE_TOOL_INVOCATIONS` = 1000: 1 つの Step で同時に `started` にできる Tool の呼び出しの数。`restore` が返す件数を、呼び出し側の操作で際限なく増やさないための上限です（超える `begin_tool_invocation` は `TaskStepError`）。
- `MAX_INPUT_DEPTH` = 32: Task の `input` の入れ子の深さ。
- `MAX_INPUT_BYTES` = 256 KiB: Task の `input` を JSON にした長さ。

`MAX_RESTORE_TOOL_INVOCATIONS`（`restore` が返す終了済みの Tool の件数、100）、`MAX_RESTORE_LOGS`（1000）も、同じく要件が定めない実装の値です。

### Working Set（Issue #85）

[Decision 0030](../../docs/decisions/0030-task-working-set-model.md)（Approved）と、Issue #85 に引き継いだ 5 つの必須の制約（Codex Review の P1）を実装しました。

- **単位と保存（Decision 0030 の 1・2 節）**: Working Set は Task に属し、Retry でも Restart でも変わりません。`create_task(repositories=[WorkingSetEntry(repository_id, role, starting_commit), ...])` で作り（通常は `target` が 1 つの Single-Repo Task）、後の変更はすべて `TaskService.change_working_set` を通します。`restore()` の `TaskSnapshot.working_set` が Working Set（Repo、役割、`starting_commit`、追加した Actor と時刻。追加順）を、`attempt.repositories`（と `previous_attempts`）が Repo ごとの状態を返します。`update_attempt` は `repository_id` で Repo を指定します（試行にない Repo は `RepositoryNotInAttemptError`）。`task_repositories.repository_id` には `repositories` への外部キーを付けません（Project の Purge は Repo の登録を消しますが、Task の履歴は残すため。`tasks.project_id` と同じ扱い）。Tool Broker は、Working Set への追加の前に Repo の登録を `RepositoryService.working_set_acl` で確かめます。
- **Repo ごとの開始 Commit（#85 の制約 1）**: `starting_commit` は `tasks` の 1 つの値ではなく Repo ごとに持ちます（Revision `0085` で `tasks.starting_commit` を削除）。途中で加わった Repo は、加わったときの Commit を持ち（`change_working_set(..., starting_commit=...)`。Tool の経路では Executor の `BaselineProvider` が渡す）、Restart はそれを使い回します。開始 Commit が不明な Repo に昇格の時点で Commit を与えるのは、どの試行でも書き込める役割になったことも変更されたこともない Repo だけです。それ以外は、その Commit がすでに変更を含むかもしれないので、不明のまま残します（fail-closed。降格・削除の検証はできず拒否されます）。一度外れて再び加わった Repo は、新しい基準を持ちます。
- **変更の種類と承認（3 節）**: 変更の種類（`WorkingSetOperation`）ごとに別の Tool（`tools.working_set.WORKING_SET_TOOL_SPECS`）で、結果の役割は Tool で決まり、引数では選べません。`referenced` としての追加だけが `SCOPED_AUTO`、それ以外（`working` / `target` への追加・昇格、降格、削除）は `STRONG_APPROVAL` です（`ToolSpec` は Operation の Level より低い `min_level` を登録で拒否します）。Broker は、Task の Project に対する `project.task.working_set.manage` と、対象 Repo（登録済みの ACL から組み立てる Repository 資源）に対する代理の Capability（追加・`referenced` の削除は `project.read`、それ以外は `project.repo.write`）の**両方**を判定します。Repo は Task の Scope の Project に登録済みでなければなりません（`working_set_repository_unresolved` / `repository_out_of_scope`）。役割に合わない Operation は `working_set_change_invalid`、役割が解決できない Repo の降格・削除は `repository_role_unresolved` です。
- **`project.task.working_set.manage` の付与と委任（#85 の制約 3）**: Project の Contributor と Manager に与え（Viewer にはない）、`delegable=True` です。Decision 0030 の変更の経路は Agent が呼ぶ Tool なので、既存の `*.manage` と同じく委任不可にすると、`referenced` の追加（`SCOPED_AUTO`）を含むすべての呼び出しが Approval の前に拒否されます。委任しても、Agent が Repo に対してできることは広がりません（対象 Repo の `project.read` / `project.repo.write` も必要で、`referenced` の追加以外は Step-up つきの `STRONG_APPROVAL`）。付与先は、Task を実行し Repo に書き込める Role（`project.task.run` / `project.repo.write` を持つ Contributor 以上）にそろえました。**この付与先と委任は、[Decision 0035](../../docs/decisions/0035-working-set-capability-grants-and-legacy-tasks.md)（Approved、2026-09-28）で Human が承認した方針です**。
- **最後の `target` の保護の直列化（#85 の制約 4）**: `change_working_set` は、Task 行の Lock（`FOR NO KEY UPDATE`）を取ってから Working Set を読み、検査と変更を同じ Transaction で行います。同時に承認された 2 つの降格は 1 つずつ判定され、後の方が `LastTargetRemovalRefusedError` になります。変更は Task の `version` を 1 増やします。
- **降格・削除と変更の破棄（3 節）**: その試行で `working` / `target` だった（または書き込みが許可された）Repo の降格・削除は、`RepositoryChangeInspector`（`TaskService(change_inspector=...)`）が Repo を調べて、worktree が clean、HEAD がその Repo の `starting_commit`、branch が push されていない、open の PR がない（保存された PR が `open` / `draft` でもない）と確かめたときだけ許します。Inspector がない（既定の `FailClosedChangeInspector`）、判定できない、失敗する、`starting_commit` が不明のときはすべて拒否します（`ModifiedRepositoryDowngradeRefusedError`）。確かめた内容は Event の `detail["discarded"]` に残し、その Repo の完了義務を外します。
- **実行中の書き込みの予約（Codex Review の指摘）**: Broker が書き込み（または `execute`）を `admit_repository_use` で許可すると、触れる Repo ごとに `task_repository_writes` に予約を 1 行作り、その id を `BrokerDecision.reservation_id` に載せます。Executor が戻るか失敗した後に `ToolBroker.record_execution` が `release_repository_use` で解放します（許可にならなかった判定は即座に解放）。解放も期限切れ（`WRITE_RESERVATION_SECONDS`: Runner の最長実行時間 24 時間より長い）もしていない予約がある Repo の降格・削除は、どの試行の予約でも `RepositoryWriteInFlightError` で拒否します。許可から実際の書き込みまでの間は worktree がまだ clean なので、その間に「破棄を確認」して義務を外し、許可済みの Executor が `referenced` になった（または Working Set から外れた）Repo に書き込む、という順序を防ぎます。Executor が落ちて予約が残った場合は期限切れの後に降格できますが、書き込みは `modified` として記録済みなので、Repo を調べて破棄を確かめない限り拒否します。
- **落ちた Process の予約の手動解除（Issue #129、Decision 0049）**: `projects.TaskWriteReleaser.release(actor, task_id, reservation_id, reason=..., session_id=...)` で、人が予約を期限より前に解放できます。順に、(1) Task の Project に対する `project.task.write_reservation.release`（Project の Manager と Owner / Admin。委任不可、Audit は `REQUIRED`、Active の Project だけ）を `Authorizer` が判定（Membership は DB の行から読む。Member でなければ `ProjectNotFoundError`）、(2) `TaskService.release_stale_repository_write` が Task の行の Lock の中で解放、(3) 同じ Transaction の Commit の前に、操作する人の Session の Passkey Step-up（`StepUpGuard`、Policy の Window 内）を確かめ、なければすべて Rollback（`StepUpRequiredError`）。解放は、Task の Queue Entry に有効な Lease を持つ Worker がいる間は `RepositoryWriteHolderAliveError` で拒否します（`queued` / `claimed` の Entry を `FOR SHARE` で Lock してから DB の時計で判定。`queued` の Entry も Lock するので、判定と Commit の間に Claim されない。生きている Worker の Executor はまだ書き込み得る）。Task の予約でなければ `RepositoryWriteNotFoundError`、解放済み・期限切れなら `RepositoryWriteNotHeldError`。`reason`（何を確かめたか）は必須で、Actor は人（`ActorKind.USER`）だけです。解放した予約の Repo は、その試行で書き込まれたものとして扱い（`modified`、Evaluation `not_run`、Review `not_started`）、Task の版を上げて `release_repository_write` の Event（状態は変えない。`detail` に予約・実行・Repo・許可と期限の時刻）を残します。Migration `0129`（Revision ID は Issue の番号。`down_revision` は `0133`、鎖は `… → 0042 → 0085 → 0133 → 0129`。統合時に並びを確認します）は `task_events.command` にこの値を加えるだけです（権限の変更なし。Downgrade は、`release_repository_write` の Event が 1 つでもあれば何も変えずに例外で止まります。追記専用の履歴からその Event は消せず、0129 より前の Code はそれを読めないためです（Issue #90、2026-09-30 の Human の判断。以前は `NOT VALID` の CHECK で Event を残していました））。HTTP の経路はまだありません。
- **Evaluation / Review の結果は記録した時点の Revision のもの（Codex Review の指摘）**: `admit_repository_use` が書き込み・実行を許可すると、同じ Transaction の中で、その Repo の Evaluation を `not_run`、Review を `not_started` に戻します（Complete には、変更後の結果をもう一度記録する必要がある）。`update_attempt` で worktree の HEAD が動き、同じ呼び出しで結果を記録しないときも同じく戻します。予約中の Repo に `approved` / `passed` を記録しようとすると `RepositoryWriteInFlightError` で拒否します（何も書かない。書き込みの途中で評価した結果になるため）。結果を書く経路は `update_attempt` だけで、完了の判定は `_require_completion` だけです。
- **実行中の書き込みと Task の Command（Decision 0035 の 5 節、Approved）**: 解放も期限切れもしていない予約がある間は、どの実行の予約でも Begin evaluation と Complete を `RepositoryWriteInFlightError` で拒否します（何も書かない）。Stop Now・Fail・Cancel・Retry・Restart などは止めず、Event の `detail["writes_in_flight"]`（Repo・試行・Retry 回数）に残します（Stop Now は Task log にも書く）。予約は実行（`attempt` / `retry_count`）ごとに記録し、前の実行は予約も試行の状態も書けません。終わった Task（Completed・Failed・Cancelled）には書き込み・実行を許可しません（`TaskNotActiveError`、Broker は `task_not_active`）。Working Set の変更も同じです。Agent の変更（`WorkingSetExecutor`）は判定された実行（`TaskContext.run`）を `change_working_set(..., run=...)` に渡し、Service は Task の行の Lock の中で、その実行が今の実行であること（`StaleRunError` / `StaleAttemptError`）と Task が終わっていないこと（`TaskNotActiveError`）を確かめます。Retry / Restart・Fail・Cancel の後まで遅れた呼び出しは何も変えません。`SCOPED_AUTO` の `referenced` の追加は Scope の Repo に触れないので、Broker が自分で Task の状態を確かめます（`task_not_active` / `task_superseded` / `task_unknown` / `task_state_unavailable`）。Human の変更は実行を名指ししないので、Failed の Task の Working Set を Retry の前に直せます。Broker は、予約を作った後に Approval の消費か Decision の記録の途中で Cancel された要求の予約を、自分で解放します（Cancel が重なっても解放は最後まで行います）。
- **履歴**: 作成時の Working Set は `create` Event の `detail["working_set"]`、以後の変更は `change_working_set` Event（状態は変わらない）に、Actor、変更前後の役割、Operation、設定した `starting_commit`、Agent の ID（Tool の経路）とともに残します。
- **Start と Complete（2・5 節、#85 の制約 5）**: `target` のない Task は `running` になりません（Start だけでなく Resume / Unblock も `NoTargetRepositoryError`。Revision `0085` より前の Task は Working Set が空のため）。Complete は、試行のすべての Repo の必要条件を満たすときだけです（`CompletionRequirementsNotMetError`、何も書かない）。`target` は Evaluation が PASS、PR が `open` か `merged`、**Review が `approved`**。変更された `working` は Evaluation が PASS。`referenced` と、**変更されていないと Backend が確かめた** `working` は条件なし。試行中に変更された Repo（書き込みか `execute` の Tool が許可された、PR がある、記録された HEAD が `starting_commit` と違う）は、降格・削除の後も、試行中に持った最も強い役割の義務を負います（変更が確かめられて破棄された場合を除く）。何も記録されていない `working`（または試行中に `working` / `target` だった）Repo は、Complete の時点で `RepositoryChangeInspector` が Repo を調べ、worktree が clean、HEAD が `starting_commit`、branch が push されていない、open の PR がないと確かめたときだけ「変更なし」とします。Inspector がない、判定できない、`starting_commit` が不明のときは「変更あり」として義務を課します（5 節の fail-closed）。`begin_evaluation` の前提は変えていません。
- **Tool Broker の役割の Ceiling（4 節、#85 の制約 2）**: `ScopedRepository.role` は Backend が保存された Working Set から埋めます（`tools.scope.with_working_set_roles(entries, snapshot.working_set)`。PAW-034 の `TaskScope.repositories` はこの値をそのまま引き継ぎます）。Scope は呼び出し側が持つ値なので古くなり得ます。Broker は、Repository に触れる呼び出しを許可する前に `TaskService.admit_repository_use` で**保存された役割**に対して同じ Ceiling をもう一度掛けます（4.1 / 4.6 節: 表が唯一の正）。詳しくは「[Tool Broker](#tool-broker--capability-policy)」の「Working Set の役割の Ceiling」です。
- **作成時の Working Set**: `create_task(repositories=...)` は、ほかの `TaskService` の Command と同じく認可をしません（呼び出し側の API 層が、作成者の `project.task.run` と各 Repo の ACL を判定してから呼ぶ前提）。作成時の `working` / `target` に追加の `STRONG_APPROVAL` は求めず、`target` のない作成は認め（`target` がない間は `running` にしない）、Orchestrator が作る Sub-task は親の Working Set の部分集合だけを持てます（`orchestrator.scope.derive_child_scope` が各 Repo の役割も親のまま渡し、どの Node の役割も Working Set を変える Capability を持ちません）。[Decision 0035](../../docs/decisions/0035-working-set-capability-grants-and-legacy-tasks.md)（Approved、2026-09-28）の 3 節です。
- **Migration**: Revision `0085`（`down_revision` は `0042`。鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087 → 0022 → 0083 → 0043 → 0030 → 0027 → 0071 → 0086 → 0088 → 0023 → 0041 → 0034 → 0108 → 0124 → 0042 → 0085`）は、2 つの Table を作り、`task_attempts` の Repo ごとの列と `tasks.starting_commit` を削除し、`task_events.command` に `change_working_set` を加えます。既存の試行の worktree / Review / PR の状態と `tasks.starting_commit` は、どの Repo のものかが記録されていないので Repo に割り当てず、**削除の前に `task_attempt_state_archive` へすべて写します**（捨てません。Application の Role には何の権限もなく、Operator が参照するための表です）。既存の Task は Working Set が空なので、`target` を加えるまで `running` にならず（Start / Resume / Unblock）、Complete できず、Repository に触れる呼び出しはすべて `repository_role_unresolved` です（この扱いは [Decision 0035](../../docs/decisions/0035-working-set-capability-grants-and-legacy-tasks.md) の 4 節として Human が承認しました）。Downgrade は列を戻し、Repo が 1 つだけの試行の値と、Repo のない試行（Revision `0085` より前の試行）の退避した値を書き戻してから、退避の表を削除します。`task_events` は追記専用なので、`change_working_set` の履歴は Downgrade 後も残し、古い値の一覧の CHECK はその行について検証しません（`NOT VALID`）。
- **Test**: `tests/test_task_working_set.py`（PostgreSQL。同時の降格、破棄の確認、完了条件、Tool から保存まで）、`tests/test_task_working_set_rules.py`、`tests/test_tools_working_set.py`、`tests/test_task_working_set_migration.py`。`tests/test_task_grants.py` が Working Set の Test を Application の Role で実行します。

### Project の状態 Gate（Issue #83）

[Decision 0008](../../docs/decisions/0008-project-membership-and-lifecycle-policy.md) の 8（2026-09-25 に Human が承認）の Gate と、その適用範囲を定めた [Decision 0020](../../docs/decisions/0020-project-state-gate.md)（2026-09-26 に Human が承認）です。Task Lane の `create_task`・Retry・Restart・**Start** と、Queue Lane（PAW-033）の `TaskQueue.enqueue` は、**新しい作業を受け入れる、または始める 5 つの操作**です。さらに `TaskQueue.claim_next` は、Active でない Project の Entry を **Claim しません**。すでに実行中の作業は止めません。
Authorizer（PAW-025）は `project.task.run` を Archived / Pending deletion で拒否しますが、判定は Command の前で、別の Transaction です。認可の後に Delete が Commit されると、削除中の Project に Task や Entry が作られてしまいます。Gate はこの競合を閉じます。

- **動き。** `TaskService(database, project_gate=...)` と `TaskQueue(database, project_gate=...)` は `ProjectGate`（Protocol。`paw_backend/tasks/project_gate.py`）を **必須の Keyword** として受け取り、5 つの操作の書き込みと **同じ Transaction の中**で `require_active(session, project_id)` を呼びます。実装（`paw_backend/projects/task_gate.py` の `ProjectStateGate`）は、Project の行を `SELECT status ... FOR SHARE` で Lock し、Active でなければ `ProjectNotActiveError`（`project_not_active`。固定文言で、Project も状態も書かない）を送出します。**何も書きません**（Task の行も、履歴も、Entry も）。Lock は書き込みの Transaction が終わるまで続きます。
- **なぜ直列になるか。** Delete 開始・Archive・Restore は、Project の行を `FOR UPDATE` で Lock します。書き込みが先に Commit されれば、削除はそれを待ち、Task は Processor が見つけて止めます。削除が先に Commit されれば、書き込みは Active でない Project を見て拒否されます（Test は、Gate に Transaction を開いたまま止まらせる継ぎ目と、別の接続が持つ Lock で、両方の順序を作ります）。
- **判定。** Active 以外（Archived、Pending deletion、Deleted）は全て拒否し、存在しない Project も同じ Error です（既定は拒否）。Retry・Restart・Start は、不正な遷移の判定（`IllegalTransitionError`）の後、Task の行の Lock を取った後で Gate を呼びます。`enqueue` は Task の ID しか受け取らないので、Task の `project_id`（変わらない列）を読んでから Gate を呼びます（存在しない Task は `TaskNotFoundError`）。
- **Gate を通さないもの。** Cancel、Fail、Stop Now、Pause、Resume、Wait、Unblock、Begin evaluation、Complete など他の Command と、`heartbeat`・`release`・`complete`・`cancel` は Project を見ません。**実行中の作業は止めません**（Archive は Task を止めず、削除待ちの Project の Task を止める Processor 自身が Cancel を発行します）。
- **層。** `tasks` は `projects` を import しません（依存は `projects.task_stop` → `tasks` の 1 方向）。Protocol を注入し、`projects` の Table と列を知るのは `ProjectStateGate` だけです。Database の Trigger で拒否する案は、別 Lane の Table を変えること、Task Lane の Test が存在しない Project の ID を使うことから採りません。
- **Gate は必須です**（[Decision 0020](../../docs/decisions/0020-project-state-gate.md) の A）。`TaskService` と `TaskQueue` の Constructor は `project_gate` を必須の Keyword とし、省略は `TypeError`、`None` や `require_active` / `active_condition` を持たない Object は拒否します（`TaskService` は `TypeError`、`TaskQueue` は `InvalidQueueingArgumentError("project_gate")`）。Gate を静かに飛ばす組み立ては作れません。Project のない Task Lane の Test と Tool の Test は、何でも通す Gate（`tests/gate_support.py` の `AlwaysActiveGate`）を **明示して** 渡します。それは Test の Support Module にだけあり、`paw_backend` のどこにも無く、Production の Code は使えません（`test_project_state_gate.GateIsMandatoryTest` が、`paw_backend` にその名前も Module の名前も現れないことを確認します）。
- **Claim の Filter（Decision 0020 の C）。** `TaskQueue.claim_next` は、Task の Project が Active でない（Archived、Pending deletion、Deleted、存在しない）Entry を **飛ばし、そのまま残します**（`queued`。Lease の切れた `claimed` の取り直しも同じ）。Project が Active に戻れば、元の優先度と `enqueued_at` の順で Claim されます（Restore の復元先は Archived なので、Unarchive の後）。Filter の条件は Gate が SQL の断片として渡し（`ProjectGate.active_condition`。`tasks` は `projects` を import しません）、Claim は Project の行を Lock しません。
  **Claim を遅くしません。** Filter は、Index `ix_queue_entries_claim_order` の順に読んだ候補の 1 件ごとに、`tasks` と Project の主キーで確かめる相関した Scalar の副問い合わせです（`EXISTS` の Join にすると、Planner が Active な Project から始めて全 Entry を読んで並べ替える Plan を選ぶことがあり、Test で確認したので採りません）。Claim は、最初に Claim できる Entry より前にある、Active でない Project の Entry を読み直すだけの追加の費用で、その数以上には読みません（Archived の Project の Entry は Unarchive まで残るので、その数がそのまま費用です。Pending deletion の Project の Entry は Processor が Cancel します）。`tests/test_project_claim_filter.py` の `ClaimFilterPlanTest` が、2 万件の履歴と 2,300 件の queued の Entry（うち 300 件が Archived の Project）で、`custom` と `generic` の両方の Plan が Seq Scan も Sort もなく Index の順に読み、読む Entry が 300 件と最初の 1 件だけであることを確認します。
- **Start。** Queued の Task を実行中にする Command（`TaskCommand.START`）は、`create_task` / Retry / Restart と同じ Gate を通ります（Task の行の Lock の後、Project の行を `FOR SHARE`）。Claim の後に Project が Archive されると、Start は `ProjectNotActiveError` で拒否され、Task は Queued のままです。Worker は Entry を `release` で返します（Orchestrator（PAW-034）の責務。返した Entry は、Project が Active に戻るまで Claim されません）。Start が先に Commit されれば、Task は実行中になり、その後の Archive は止めません。Test: `StartGateTest`（Archive が先、Start が先、Claim → Archive → Start → `release` → Unarchive → 再 Claim）。
- **Lock の順序と待ち。** Retry / Restart / Start は Task の行、次に Project の行です。`create_task` と `enqueue` は Project の行だけです（`enqueue` は Task の行を明示的には Lock しません。外部キーの確認が取る `FOR KEY SHARE` は、Task の Command の `FOR NO KEY UPDATE` と衝突しません）。停止の Processor も Task の行、次に Project の行で、Project 側は Project の行を持ったまま Task の行を待たないため、循環しません。待ちは `ProjectStateGate(lock_timeout_ms=3000)` で有界です。`lock_timeout` をその 1 文だけに設定して元へ戻すので（Task Lane 自身の Lock の待ちは変わりません）、超えると `ProjectBusyError`（再試行できる）で、何も書きません。
- **権限。** 新しい権限は要りません。`FOR SHARE` は SELECT と、その Table の 1 列以上の UPDATE を要求します。Application の Role は `projects`（Migration `0026`。`status` を含む 7 列）と `tasks`（Migration `0032`）に持っています。Gate が読むのは `projects.status` だけで、Project を書きません。`tests/test_projects_grants.py` が Gate の Test を Superuser でない Role で実行し、権限の表が変わっていないことも確認します。
- **Audit。** Task Lane も Queue も Audit を持たない（認可をしない）ため、Gate も書きません。拒否を記録するのは、認可した側（API 層。PAW-022）です。
- **同じ Transaction に Step を足す（`in_transaction`）。** `TaskService.execute(..., in_transaction=step)` は、Command の書き込み（Task の行と履歴）の後、Commit の前に、`step(session, task_id, project_id)` を同じ Transaction で実行します。Step が送出したものは Command 全体を Rollback し、そのまま伝わります（Listener も動きません）。Backend 内部の差し込み口で、要求のデータから作ってはいけません。停止の Processor が、Project の行の `FOR SHARE` と Entry の Cancel を Cancel の Transaction に入れるために使います（[Delete 開始時の Task 停止](#delete-開始時の-task-停止outbox-と-processor)）。Test: `tests/test_task_in_transaction.py`。
- **呼び出し側の Session は、Transaction の中でなければ拒否します。** Gate の `require_active(session, ...)`（`ProjectStateGate`。内部の `share_lock_status` が確かめます）と `TaskQueue.cancel_in(session, ...)` は、呼び出し側の Transaction の中で Lock し、書きます。Transaction のない Session（新しく開いただけの Session、Commit / Rollback の後の Session）で実行すると、SQLAlchemy が Transaction を黙って始め、Session を閉じるときに Rollback するため、Lock は書き込みを守る前に外れ、書き込みは「済んだ」と報告されたまま消えます。そこで両方とも、`AsyncSession` でないもの（`InputProblem.NOT_A_SESSION` / `InvalidQueueingArgumentError`）と、`session.in_transaction()` が偽のもの（`InputProblem.NO_TRANSACTION` / `InvalidQueueingArgumentError`）を、SQL を 1 文も送る前に拒否します（`session.begin()` の中と、最初の文が自動で Transaction を始めた後は通ります。その Transaction を Commit / Rollback するのは呼び出し側です）。`TaskService.execute(in_transaction=step)` の Step が受け取る Session は、Service 自身の `session.begin()` の中のもので、Transaction の外の Session が渡ることはありません（Test が Step の中で確かめます）。
- **条件つきの Queue の取消。** `TaskQueue.cancel(task_id, only_if_task_terminal=True)` は、Task の行を `SELECT ... FOR SHARE` で Lock し、Task が Completed / Failed / Cancelled のときだけ Entry を Cancel します。「Task が終わったので Entry は無駄」という判断が、Entry を Cancel する前に古くならないようにするためです（先に Commit された Restart の Entry は残り、後の Restart は取消の Commit まで待ちます）。`cancel_in(session, task_id, ..., only_if_task_terminal=...)` は同じことを呼び出し側の Transaction で行い、Commit も Rollback もしません。**`session` は Transaction の中でなければ拒否します**（`session.in_transaction()` が真。`session.begin()` の中か、最初の文が自動で Transaction を始めた後。そうでない Session で実行すると、SQLAlchemy が Transaction を黙って始め、Session を閉じるときに Rollback されるため、取り消していない Entry を `True` で報告してしまいます。`InvalidQueueingArgumentError("session")`、SQL は 1 文も送りません）。Test: `tests/test_queueing_conditional_cancel.py`。Queue が `tasks` を読むのは、`enqueue` の `project_id`、`claim_next` の Filter、条件つきの取消の `state` の 3 か所だけで、`tasks` を書くことはありません。

Test: `tests/test_project_state_gate.py`（5 つの操作 × Active 以外の状態、書き込みが残らないこと、Lock が Commit まで続くこと、有界の待ちと `lock_timeout` の復元、引数、Gate の必須化と Production に `AlwaysActiveGate` がないこと、Delete と書き込みの両方の順序の競合）、`tests/test_project_claim_filter.py`（Claim の Filter、Start、Claim と Archive の競合、Plan）、`tests/test_tasks_project_index.py`（Index の Migration の Up / Down / Up と Autogenerate の差分なし、Plan）。これらは `test_projects_grants.py` が Superuser でない Role でも実行します。

Migration `0083`（Index だけ。Table を作らないので権限の変更はありません）の `down_revision` は `0022` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087 → 0022 → 0083`）。


### Migration は Application の Role に権限を与える（Contributor 向けの規則）

Migration と Application が別の Role のとき（推奨の構成）、Table の Owner は Migration の Role です。
Migration が何も与えなければ、Application は `permission denied` になります。
**Table を作るすべての Migration は、その Table ごとに `grant_app_privileges` を呼びます**。必要最小限の権限だけを選んでください。

```python
from paw_backend.db_roles import grant_app_privileges


def upgrade() -> None:
    op.create_table("tasks", ...)
    # 既定は SELECT のみ。INSERT / UPDATE / DELETE は必要なときだけ指定する。
    grant_app_privileges(
        op, "tasks", select=True, insert=True, update_columns=("status", "updated_at")
    )
```

- 引数: `grant_app_privileges(op, table, *, select=True, insert=False, update=False, delete=False, update_columns=None)`。
  `update_columns` を指定すると、その列だけに `UPDATE (列, ...)` を与えます（`update=True` とは併用できません）。
- `PAW_APP_DATABASE_ROLE` を環境から読みます。**未設定（Role を分けない開発）のときは何も与えず、エラーにもしません**（`PUBLIC` の権限だけは外します）。
  設定されているときは名前を検証し（`public`、`pg_*`、`postgres` などは拒否）、Role が存在しなければ Migration を失敗させます（Table も残りません）。
- DELETE は `delete=True` のときだけ、TRUNCATE、ALTER、DROP、GRANT OPTION は与えません。識別子は検証したうえで Quote し、SQL の文字列に埋め込みません。
- UUID の主キーを使う Table に Sequence の権限は要りません。Sequence を使う Table を作る場合は、その Migration で明示的に権限を与えてください。
- 例外: Migration の Role だけが使う Table は、Module に `NO_APP_GRANTS = {"table": "理由（15 文字以上）"}` を書きます。
- `tests/test_migration_grants.py` が、`migrations/versions/` のすべての Migration を調べます。
  `op.create_table`（または生の `CREATE TABLE`）で作った Table に `grant_app_privileges` も `NO_APP_GRANTS` もない Migration があると失敗します。

## Task Queue / Budget / Loop 検知

PAW-033（Revision `0033`）で実装しました。`paw_backend/tasks/queueing/` は、PAW-032 の Task Lifecycle（`paw_backend/tasks/`）を変更せずにその上へ載せた部品です。
**HTTP の Endpoint も Orchestration もありません**（Orchestration は [PAW-034](#dag-agent-orchestrator) が実装しました）。Orchestrator が呼ぶ部品だけです。認可も行いません（Endpoint を作る側が権限を確認してください）。
状態は全て PostgreSQL にあり、Process のメモリには何も持たないため、複数の Worker Process が同じ Table を同時に使えます。

| Module | 内容 |
| --- | --- |
| `domain.py` | Priority、Budget の種類と Preset（データ）、Verdict / Decision の値、Loop の閾値。DB なしの純粋な定義 |
| `task_queue.py` | `TaskQueue`: 追加（Project の状態 Gate つき。[Project の状態 Gate](#project-の状態-gateissue-83)）、優先度順の取得（Claim）、Lease、返却・完了・取消（Task が終了しているときだけの条件つきの取消を含む） |
| `budget.py` | `BudgetTracker`: 6 種類の消費の記録と、上限の判定 |
| `loop.py` | 失敗の Signature、Loop 判定（`evaluate_loop`）、履歴を持つ `LoopDetector` |
| `escalation.py` | `decide_next_action`: Budget と Loop の判定から次の行動を 1 つ決める |
| `validation.py`、`errors.py`、`sql.py` | 引数の検証（型を変換せず拒否する）、固定文言の Error、DB Error の判別（SQLSTATE と制約名だけを見る） |
| `models.py`、Migration `0033` | `queue_entries`、`budget_usages`、`loop_failure_signatures`。どれも `tasks.id` への実 Foreign Key を持つ |

Table 名は `task` で始めません。PAW-032 の Test が `task` で始まる Table を全て検査するためです。

**Application の Role の権限**（Role を分ける構成、`PAW_APP_DATABASE_ROLE`）: Migration `0033` は 3 つの Table のそれぞれに [`grant_app_privileges`](#migration-は-application-の-role-に権限を与えるcontributor-向けの規則) で、Service が実行する文に必要な最小の権限だけを与えます。TRUNCATE と、Table 単位の UPDATE はどこにも与えません（`PUBLIC` の権限は外します）。

| Table | Application の Role の権限 | 理由 |
| --- | --- | --- |
| `queue_entries` | SELECT、INSERT、UPDATE は `status`、`claimed_by`、`claimed_at`、`lease_expires_at`、`claim_count`、`finished_at` の列だけ。DELETE なし | 追加は INSERT（生成された `id` を読み戻すので SELECT）。Claim・Heartbeat・返却・完了・取消は Lease と状態の列だけを更新する（`FOR UPDATE SKIP LOCKED` も UPDATE 権限が要る）。`task_id`、`priority`、`priority_rank`、`enqueued_at`、`id` は変更できないため、侵害された Application でも、待っている Task の優先度や順序を書き換えられない。取消は状態の変更で、終わった Entry は履歴として残る |
| `budget_usages` | SELECT、INSERT、UPDATE は `preset`、`limit_value`、`consumed`、`running_since`、`runtime_generation`、`settled_through` の列だけ。DELETE なし | `set_preset` は INSERT ... ON CONFLICT DO UPDATE（`preset`、`limit_value`）。`record` と `stop_runtime` は `consumed` への原子的な加算、`start_runtime` / `stop_runtime` は `running_since`、`start_runtime` は `runtime_generation` への加算、`stop_runtime` は停止の Cutoff である `settled_through`。キー（`task_id`、`kind`）と `created_at` は変更できず、Budget は削除されない |
| `loop_failure_signatures` | SELECT、INSERT、DELETE。UPDATE なし | `record_failure` が追加し（試行を確認するため `tasks` の行を `FOR SHARE` で Lock する。PAW-032 で付与済みの `tasks` の SELECT と列単位の UPDATE で足り、追加の権限は不要）、Window から外れた行を削除する。`clear_previous_attempts`（Restart の後の掃除）は、Task の現在の試行より前の試行の行だけを削除する（現在の試行との比較も `tasks` の SELECT で足りる）。この Table は Hash の Window で履歴ではない（何が起きたかの記録は `task_events`）。保存された失敗は編集できない。PAW-033 で Application が行を削除するのは、ここだけ |

`budget_usages` の `preset` と `limit_value` は Application が更新できます（Owner / Admin が Preset を上げる操作のため）。Preset を変えてよいかの認可は、Endpoint を作る側の責務です。
`tests/test_queueing_grants.py` が、Migration を実際にこの構成で実行し、Superuser でない Role で Queue・Budget・Loop・Flow の Test（同時 Claim を含む）を全て実行します。あわせて、この表と Role の権限が一致すること、優先度や Key の変更、削除、Schema の変更が拒否されることを確認します。

### Queue（HIGH / NORMAL / LOW）

- 優先度は `HIGH` > `NORMAL` > `LOW` です。通常の User Task は `NORMAL`、Background の Memory 整理・Research 更新は `LOW` を想定します（[要件](../../REQUIREMENTS.md)の「Task Queue / Priority / Preemption」）。
- 次に開始する Entry は、優先度、`enqueued_at`（先着順）、`id` の順で決まります。要件に Aging / 飢餓防止の規則はないため、**ありません**。`HIGH` が続く間、`LOW` は待ち続けます。
- 優先度は開始の順序にだけ影響します。`HIGH` の到着で実行中の Entry は中断されません（Preemption は Queue の責務ではありません）。
- 1 つの Task が持てる有効な Entry（`queued` または `claimed`）は 1 つだけです（Partial Unique Index）。完了・取消済みの Entry は残り、Retry / Restart の後で新しい Entry を追加できます。
- Queue は `tasks` を変更しません。読むのは 3 か所です（Issue #83）: `enqueue` が Gate のために Task の `project_id` を、`claim_next` が Active でない Project の Entry を飛ばすために Task の `project_id` と Project の状態を（Gate が渡す SQL の条件）、`cancel(only_if_task_terminal=True)` が Task の `state` を読みます。Orchestrator が `claim_next` と PAW-032 の `start` を組み合わせます（Start は Gate を通ります）。
- Owner / Admin による優先度の引き上げ操作は、この Issue の範囲外です。

**Claim と Lease。** `claim_next(worker_id)` は、次の Entry を 1 つ、その Worker へ Lease します。
Claim できるのは `queued` の Entry と、Lease が切れた（`lease_expires_at <= now`）`claimed` の Entry です。後者は元の優先度・`enqueued_at` の位置のまま再び Claim されます（自動の再取得。定期実行の Sweeper は不要です）。
Lease が有効なのは `lease_expires_at > now` の間だけで、期限の瞬間に失われます。`heartbeat`、`release`、`complete` ができるのは有効な Lease を持つ Worker だけで、それ以外（未 Claim、他の Worker、取消済み、期限切れ、存在しない Entry）は全て同じ `LeaseLostError` です。
そのため、同じ瞬間に有効な Lease を持つ Worker は最大 1 人です。期限を過ぎた Worker が完了を報告しても拒否されるので、Worker は期限より十分短い間隔で `heartbeat` してください。
**Claim の世代（Fencing token）。** Lease を識別するのは Entry の `id` と Worker の id だけでは足りません。Lease が切れた Worker の Entry が、**同じ Worker id**（設定で固定した id の再起動した Process など）に再び Claim されると、まだ動いている古い実行は、`claimed_by` も新しい Lease も満たしてしまい、新しい Claim の Heartbeat・返却・完了を行えてしまいます。そこで、Claim のたびに 1 増え、減ることも戻ることもない `claim_count`（Reclaim も、`release` 後の再 Claim も数える）を Lease の世代とします。`claim_next` が返す `QueueEntry.claim_count` を、Worker は `heartbeat(entry_id, worker_id, claim_count)`、`release(...)`、`complete(...)` の**必須の引数**として渡します（省略できると、渡し忘れた呼び出しが保護されないため、必須です）。Entry の現在の `claim_count` と違う世代は、Worker id が同じでも `LeaseLostError` になり、何も変更しません。`claim_count` は 1 以上の `int` で、範囲外・`bool`・`None` は `InvalidQueueingArgumentError("claim_count")` です（[Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md) の 7）。
**Lease の確認（`holds_lease`、Issue #126）。** `holds_lease(task_id, lease)` は、`QueueLease(entry_id, worker_id, claim_count)`（`QueueLease.of(entry, worker_id)`）が、いま `task_id` の Entry の有効な Lease かを返します（`heartbeat` と同じ規則: `claimed`、同じ Worker、同じ世代、`lease_expires_at > now`。時刻は Database の時計）。**読み取りだけ**で、行を Lock せず、何も変えません（Lease を延長するのは Heartbeat だけ）。Tool Broker が全ての Tool 呼び出しの前に尋ねる Fencing Token の確認です（[Decision 0046](../../docs/decisions/0046-tool-call-lease-fencing.md)）。
**時計。** Queue が信頼する時計は **Database の時計だけ**です。`enqueued_at`、`claimed_at`、`lease_expires_at`、`finished_at` と「Lease が切れたか」の判定は、全て SQL の中で PostgreSQL の `clock_timestamp()`（評価した瞬間の壁時計）を使います。`now()` は使いません（方針は [Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md) の 6 で、2026-09-25 に Human が承認しました）。`now()` は Transaction の開始時刻で固定されるため、行の Lock を待った後の判定に、待つ前の古い時刻が使われてしまいます。実際の動作は次のとおりです。
- **1 つの文の中では時計を 1 回だけ読みます。** 時計を使う文は、先頭に `WITH clock AS (SELECT clock_timestamp() AS ts)` を付け、文の中の「現在の時刻」と「現在 + `lease_seconds`」は全てこの CTE の 1 つの値を参照します（揮発性の関数を含む CTE は 1 回だけ評価されます）。そのため、Lease を与えるときの `claimed_at` と期限はちょうど `lease_seconds` 離れます（`clock_timestamp()` を文の中に 2 回書くと、2 回読まれて数マイクロ秒ずれます）。
- **文をまたぐと、文ごとに読み直します。** `claim_next` は 1 Transaction の 2 文で、先頭の行を選ぶ文（期限切れの判定）と、その行を更新する文（`claimed_at` と期限）が別々に時計を読みます。後者の値は前者の値以後です。`SKIP LOCKED` は待たず、選んだ行は自分が Lock しているので、その間に Lease の状態は変わりません。
- **Lease を判定する更新は、行の Lock を先に取ります。** `UPDATE` は行の Lock を待つ**前**に `WHERE` を判定し、Lock を持っていた側が Rollback した場合は判定し直さないので、`clock_timestamp()` を使うだけでは不十分です。そこで `heartbeat` / `release` / `complete` は、まず行を `SELECT ... FOR UPDATE` で Lock し（待つのはこの文）、次の文で、Lock を得た後に読んだ時刻で Lease の期限を判定して更新します。
- **Lease を判定しない文は、待つ前に読んだ時刻を保存します。** `enqueue` の `enqueued_at` と `cancel` の `finished_at` は 1 つの文で書くため、同じ Task の別の `enqueue`（未 Commit）や、`cancel` の対象行の Lock を待つと、待つ前に読んだ時刻（待った時間だけ古い値）になります。先着順と記録のための時刻で、Lease の有効・失効は決めません。

Worker が各自の時計を渡す方式では、時計が進んでいる Worker や誤って未来の時刻を渡した呼び出しが、まだ有効な Lease を「切れた」と判定して Entry を奪い、同じ Task を 2 つの Worker で始めさせられます（同様に過去の時刻で待ち行列の先頭へ割り込めます）。Database の時計なら、全ての Process が 1 つの基準を共有します。
各 Method（`enqueue`、`claim_next`、`heartbeat`、`holds_lease`、`release`、`complete`、`cancel`）の `now` は省略でき、省略（`None`）が Database の時計です。**本番のコードは `now` を渡してはいけません。** 明示の `now`（Timezone 付きの `datetime`）は Test のための継ぎ目で、`TaskQueue(database, allow_explicit_now=True)` で作った Queue だけが受け取ります。それ以外の Queue は `InvalidQueueingArgumentError("now")` で拒否するので、既定の Queue では呼び出し側が時刻を差し込めません（[Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md) の 6）。継ぎ目は、既存の Test をそのまま使えるように、Constructor で時計を差し替える方式ではなく Method の引数で残しています。
限界: 基準は 1 つの PostgreSQL Server の時計です。Failover などで別の Server の時計へ切り替わる場合の時計のずれは扱いません（Lease は数十秒以上なので、通常の NTP の精度では問題になりません）。Runtime の Timer（`BudgetTracker`）も同じ Database の時計を使います（下の Budget の節。以前は Process の時計でしたが、Host ごとに時計が食い違うと Runtime を少なく数えられるため、Database の時計へ一本化しました）。

**行ロック。** `claim_next` は 1 Transaction で、Claim できる行のうち先頭を `SELECT ... ORDER BY ... LIMIT 1 FOR UPDATE SKIP LOCKED` で選び、その行を更新します。他の Transaction がロック中の行は待たずに飛ばします。
したがって、競合する複数の Claimer が同じ Entry を得ることはなく、互いを待たず、Claim できる Entry がロック中の 1 つだけなら `None` がすぐに返ります。
`heartbeat`、`release`、`complete` は、1 Transaction の中で、まず行を `SELECT ... FOR UPDATE` で Lock し、次に Worker id・Claim の世代・Lease の期限を条件にした `UPDATE ... RETURNING` を行います（時計の項のとおり、期限は Lock を得た後の時刻で判定します）。`cancel` は条件付きの単一の `UPDATE` で、行の Lock を先には取りません。`only_if_task_terminal=True` のときは、先に Task の行を `SELECT state ... FOR SHARE` で Lock し（Task の Command が持つ `FOR NO KEY UPDATE` と衝突するので、実行中の Command を待ち、次の Command を止めます）、Task が終了しているときだけ、同じ `UPDATE` を行います。`cancel_in(session, ...)` は同じ操作を呼び出し側の Transaction で行います。
Test は別々の DB 接続を持つ複数の Claimer で、同じ Entry を 2 人が得ないこと、ロック中の行を待たないことを実 PostgreSQL で確認します。

**Index（履歴が増えても Claim が遅くならないこと）。** 完了・取消済みの Entry は消さずに残すため、`queue_entries` は使うほど、有効な（`queued` / `claimed` の）Entry より終わった Entry のほうがはるかに多くなります。Claim の Index `ix_queue_entries_claim_order`（`priority_rank`、`enqueued_at`、`id`）と、Task の有効な Entry を探す `uq_queue_entries_one_active_per_task`（`task_id`）は、どちらも `WHERE status IN ('queued', 'claimed')` の Partial Index です。PostgreSQL は、文の条件が Index の条件を含意すると証明できるときだけ Partial Index を使えます。Driver は何度も実行する文を Prepared Statement にし、PostgreSQL は値を使わない汎用の Plan（`plan_cache_mode = force_generic_plan` と同じもの）を Cache できます。その Plan では、`status` が Bind Parameter だと証明できず、Index が使われません。`claim_next` は終わった Entry も含めて全行を読んで並べ替え、`cancel` は全行を読むため、Claim の遅さが過去の全 Entry の数に比例して増えます。そこで、`claim_next` の `status = 'queued'` / `status = 'claimed'` と `cancel` の `status IN ('queued', 'claimed')` は、`bindparam(..., literal_execute=True)` で **SQL の文面に書き込みます**（`task_queue.py` の `_inlined()` / `_active()`。PAW-032 の `_tool_call_started()` と同じ手法です）。値は 2 つの定数なので、Plan を使い回せなくなる代償はありません。Test（`IndexPlanTest`）は、終わった Entry が 2 万件ある Queue に有効な Entry が 4 つある状態で、値ごとに立てる Plan（`force_custom_plan`）でも汎用の Plan（`force_generic_plan`）でも、Claim の選択は Seq Scan と並べ替えがなく `ix_queue_entries_claim_order` だけを使うこと、`cancel` は Seq Scan がなく `uq_queue_entries_one_active_per_task` だけを使うこと、Entry の `id` で行う Lock と更新は主キーを使うことを確認します。

### Budget（Preset と 6 種類の上限）

Task ごとの実行予算で、User / Admin 単位の Quota（別の仕組み）とは独立です。種類は次の 6 つです（`BudgetKind`）。
Runtime と GPU 時間の単位は整数の秒、他は個数です。記録する量は 0 以上の `int` だけで、`float`（有限でも）、`bool`、文字列、`None` は拒否します。

| 種類 | 記録 |
| --- | --- |
| `runtime_seconds`（max runtime） | `start_runtime` / `stop_runtime(task_id, generation)` が、Database の時計で測る（`record` は不可） |
| `steps`、`retries`、`tool_calls`、`tokens`、`gpu_seconds` | `record(task_id, kind, amount)` |

- **Preset。** Standard / Long / Unlimited は `domain.PRESET_LIMITS` のデータです。`set_preset` が Task の 6 行を作り（または上限だけを更新し、消費は保ちます）、上限をその Task の行へ写します。
  Preset を設定していない Task は `BudgetNotConfiguredError` になり、無制限とは**みなしません**。
- **超過の定義。** `消費量 + planned > 上限` のとき、その種類が `EXCEEDED` です。上限ちょうどまで使うのは超過ではなく（`max 50 steps` は 50 まで）、`check(task_id, planned={kind: 1})` で「もう 1 つ実行できるか」を調べられます。
  `EXCEEDED` の Verdict は、超過した種類をすべて、宣言順で返します。要件に警告の閾値はないため、`WARN` はありません。
- **原子性。** `record` は `UPDATE ... SET consumed = LEAST(consumed + :amount, 上限) ... RETURNING` の 1 文で、複数 Process が同時に記録しても増分は失われません。消費量は `10^15` で飽和し、Overflow しません。
- **Runtime。** `start_runtime` が `running_since` を保存し、`stop_runtime` が経過した整数秒（切り捨て、負にはならない）を加えて消します。実行中は `usage` / `check` が経過分を足して返しますが、書き込みません。同時の `stop_runtime` が時間を二重に加えることはありません。
- **Runtime の時計は Database の時計だけです。** Timer の端点（`running_since`、`settled_through`）と経過時間は全て、SQL の文の中で読む PostgreSQL の `clock_timestamp()` です。文は `WITH clock AS (SELECT clock_timestamp() AS ts)` で始まり、1 つの文の中では時計を 1 回だけ読みます（Queue と同じ方式。`now()` は使いません）。実行中の `usage` / `check` / `set_preset` も、行を読んだ文が読んだ Database の時刻で経過分を数えます。Process の時計は一切読みません。Host ごとに時計が食い違っていても（Process の時計だと、時計が進んだ Host が書いた `settled_through` が、遅れた Host の置き換えの Session の `running_since` を未来へ押し出し、その Session の Runtime が 0 と数えられて上限を回避できました）、全ての Worker が 1 つの基準を共有するので、数える秒は変わりません（[Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md) の 10）。
  本番のコードは `BudgetTracker(database)` だけで作ります。`clock`（Timezone 付きの `datetime` を返す引数なしの callable）は Test のための継ぎ目で、`BudgetTracker(database, clock=..., allow_explicit_clock=True)` でだけ受け取ります（`TaskQueue` の `allow_explicit_now=True` と同じ考え方）。それ以外は `InvalidQueueingArgumentError("clock")` で拒否するので、既定の Tracker には Process の時刻を差し込めません。継ぎ目の時計は Database の時計の代わりに、その値を文へ束縛します（Test が時間を動かすため）。1 つの Database に、Test の時計の Tracker と Database の時計の Tracker を混在させてはいけません。
- **Timer の時刻の順序。** Database の時計は、行の Lock を待つ**前**に読まれ（Queue の時計の項と同じ）、壁時計は後ろへ戻り得ます（NTP の Step、別の Server への Failover）。そこで `stop_runtime` は、精算した Cutoff を `settled_through`（`greatest(now, running_since)`）に記録し、`start_runtime` は Timer を `greatest(now, settled_through)` から始めます（どちらも行を Lock する文の中で計算します。`greatest` は `NULL` を無視するので、まだ停止していないときは `now` です）。競合する `stop_runtime` が、より後の時刻（たとえば t=150）まで精算して `running_since` を消した**後**に、それより前の時刻（t=100）を読んで待っていた `start_runtime` の文が実行されても、新しい Timer は t=150 から始まり、100〜150 が二重に数えられることはありません。Cutoff は前にしか進まないので（`running_since` は常に `settled_through` 以上で、CHECK でも守ります）、数える区間は重なりません。`stop_runtime` は Cutoff より前の時刻を読んでも 0 秒を加えるだけです。Cutoff は、Database の時計への一本化で Host 間の食い違いには不要になりましたが、上の 2 つの競合（読んでから待つ間、時計の後戻り）を防ぐので残しています（Column・CHECK・Grant はすでにあり、費用はありません）。限界: 文は時計を Lock の待ちの前に読むので、`stop_runtime` が別の Transaction の Lock を待った時間（通常はミリ秒）は数えません（`stop_runtime` は切り捨てで整数秒に丸めます）。
- **Runtime の Session（Fencing）。** `start_runtime` は呼ぶたびに新しい Runtime の Session を始め、その世代（`runtime_generation`、1 以上の `int`。増える一方で、Timer が止まっても戻りません）を返します。Worker は、その世代を `stop_runtime(task_id, generation)` の**必須の引数**として渡します。現在の世代と違う `stop_runtime` は、何も変更せず `StaleRuntimeSessionError`（`code` は `runtime_session_stale`）にします。Lease が切れて Entry が Reclaim された古い Worker や、Restart 前の実行が遅れて `stop_runtime` を呼んでも、新しい Session の `running_since` と累積の Runtime には触れず、`check` は新しい Worker の Runtime を数え続けます（上限を回避できません）。Session の世代は Queue の `claim_count` と同じ考え方ですが、`claim_count` は Entry ごとに 1 から数え直す（Restart の新しい Entry と衝突する）ため、専用の Counter にしています。
  すでに Timer が動いているときの `start_runtime` は、Session を**引き継ぎ**ます（`running_since` と `settled_through` はそのままで、それまでの時間は失われず二重にも数えられません。前の世代は古くなります）。同じ世代の `stop_runtime` を 2 回呼ぶと、2 回目は何も変えず現在の Runtime を返します。渡す世代の型・範囲の誤り（`bool`、0 以下、文字列など）は `InvalidQueueingArgumentError("generation")` です。Preset の変更（`set_preset`）は世代を変えません（[Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md) の 10）。
- **Unlimited。** 6 つの数値の上限を無くすだけです。Loop 検知（下記）、Stop Now、Critical safety / resource protection による停止は Preset と無関係で、Unlimited の Task でも有効です。消費量の記録も続きます。
  要件は Unlimited に別の数値の上限を定めていないため、設けていません。
- 子 Agent が親の Budget を超えないこと（[要件](../../REQUIREMENTS.md)）は、Sub-Agent を扱う PAW-034 の責務です。

**Preset の値は暫定値です。** 要件は Preset の名前だけを定め、数値を定めていません（具体的な閾値は実装時の選択）。次の値は、実測に基づかない**暫定値**で、[Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md)（Approved）で暫定値として承認されています（2026-09-25）。値は `domain.PRESET_LIMITS` のデータなので、後で変えても Migration は要りません（変えるときは、新しい Decision から `Supersedes` します）。

| 種類 | Standard | Long | Unlimited |
| --- | --- | --- | --- |
| `runtime_seconds` | 3,600（1 時間） | 14,400（4 時間） | 上限なし |
| `steps` | 50 | 200 | 上限なし |
| `retries` | 10 | 20 | 上限なし |
| `tool_calls` | 300 | 1,200 | 上限なし |
| `tokens` | 1,000,000 | 4,000,000 | 上限なし |
| `gpu_seconds` | 3,600 | 14,400 | 上限なし |

### Loop 検知

同じ失敗の繰り返しを検知し、同じ方法を止め、別の方法を試し、それでも失敗するなら上位の Agent へ渡します。Loop の検知だけで Task を `failed` にはしません。
Budget の Preset とは無関係に動きます。

- **Signature。** 失敗を `sha256(error_class + "\x1f" + step + "\x1f" + 正規化した Message)` の 16 進 64 文字にします。Message の正規化は、先頭 2000 文字、NFKC、小文字化、UUID / 16 進 / 数字の置換、空白の圧縮です（`loop.normalize_failure_message`）。
  そのため「Timeout after 30s」と「timeout after 45s」は同じ失敗です。**Message の原文、Error class、Step 名は保存せず**、`loop_failure_signatures` は Signature、方法の番号（`approach`）、Task の試行（`attempt`）だけを持ちます。
- **入力の検証。** `error_class`、`step`、`message` は、Signature を計算する前に（Database に触れる前に）検証します。`error_class` と `step` は空白だけ・制御文字（NUL を含む）・長さの超過を、`message` は `str` でないものを、`InvalidQueueingArgumentError` で拒否します。さらに、3 つとも**Surrogate 文字（U+D800〜U+DFFF。JSON の `"\ud800"` などから生じ、UTF-8 にできない不正な Unicode）を含むと**、Hash の計算で `UnicodeEncodeError` が漏れる代わりに、同じ `InvalidQueueingArgumentError`（`parameter` は `error_class` / `step` / `message`）で拒否します。値はエラーに含めません。`message` は、先頭 2000 文字への切り詰めの前の全体を検査します（切り捨てられる部分の Surrogate も拒否するので、結果は切り捨ての位置に依存しません）。`message` の NUL は拒否しません（Hash にするだけで保存しないため、書き込みのエラーにならず、拒否すると繰り返される失敗を記録できなくなるため）。呼び出し側は、Surrogate を含み得る出力（`errors="surrogateescape"` で読んだ Process の出力など）を、渡す前に整形してください。拒否のままとし、整形は Worker 側で行うことは [Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md) の 9 で承認されています（2026-09-25。この規約は PAW-034 の受け入れ条件に追記しました）。
- **判定。** 直近 `window_size` 件（10）のうち、最後の失敗と Signature も `approach` も同じ件数（連続でなくてよい）を `repeats` とします。
  `repeats < repeat_threshold`（3）は `CONTINUE`。それ以上なら Loop で、`approach < max_alternatives`（1）なら `TRY_ALTERNATIVE`、そうでなければ `ESCALATE` です。
  Orchestrator は `TRY_ALTERNATIVE` の後に `approach` を 1 増やして次の失敗を記録します（0 が元の方法、1 が最初の代替）。新しい `approach` は、その中で改めて 3 回繰り返すまで `ESCALATE` になりません。
- 判定は Deterministic で、同じ履歴には常に同じ結果を返します（`evaluate_loop` は純粋関数）。`LoopDetector.record_failure` は履歴へ追記し、1 Task あたり `window_size` 件を超えた古い行を消します。同じ Task への同時の記録は直列化されます。
  Restart で新しい試行を始めたら、**Restart の Command が Commit された後に** `clear_previous_attempts(task_id)` で古い試行の行を掃除してください。これは Task の**現在の試行より前**の試行の行だけを削除し、削除した件数を返します（未知の Task と、前の試行がない Task は 0）。Restart が Commit された後、この掃除が走る前に新しい試行が記録した失敗は、現在の試行のものなので**削除されません**（Task 全体を消す `clear` は、その失敗も消してしまうため、なくしました）。現在の試行は同じ文で `tasks.attempt` から読み、`tasks.attempt` は増えるだけなので、途中で Restart が Commit されても、削除が減るだけです。同じ Task 単位の Advisory Lock（`record_failure` と同じもの）を Transaction の間ずっと取るため、書き込み中の `record_failure` とは直列になります。掃除は正しさに必要ではなく（下の読み取りの規則のため、古い行は読まれません）、Table を小さく保つためのものです。
- **試行（Attempt）による Fencing。** `record_failure(task_id, *, attempt, error_class, step, message, approach=0)` の `attempt` は**必須**で、報告する Worker が開始された試行の番号（PAW-032 の `TaskEvent.attempt`。Step・Log・Tool の書き込みが持つものと同じ）です。`tasks.attempt`（Restart が 1 増やす既存の Counter）と違う試行の報告は `StaleAttemptError` で拒否し、何も書きません（未知の Task は先に `TaskNotFoundError`）。そのため、Restart の後に古い Worker が遅れて失敗を報告しても、新しい試行の履歴には入りません（`clear_previous_attempts` の前でも後でも）。
  確認と書き込みの間に Restart が割り込まないよう、`record_failure` は Task の行を `SELECT ... FOR SHARE` で Lock し、Transaction の終わりまで持ちます。Restart（PAW-032 の Command は `FOR NO KEY UPDATE` を取る）は、進行中の記録の Commit を待ってから実行されます。したがって、Commit された失敗は、Commit の時点で現在だった試行のものです。`FOR SHARE` は他の `record_failure`（Advisory Lock が直列化する）や外部キーの確認（`FOR KEY SHARE`）とは競合しません。
  失敗の行は、報告された試行（`attempt`）を持ち、**Task の現在の試行の行だけ**が判定に使われます（`history`、`assess`、`record_failure` が返す判定）。そのため、Restart が Commit された瞬間から、新しい試行は空の履歴で始まります（`clear_previous_attempts` の前でも同じで、古い行と一緒に数えて、新しい試行の最初の失敗が Loop と判定されることはありません）。Window の上限（`window_size`）は Task 全体の行数にかかり、現在の試行の行は古い試行の行より常に新しいため、古い行から先に消えます。
  試行の番号は既存の PAW-032 の Counter をそのまま使います（[Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md) の 8）。Retry（同じ試行のやり直し）は試行を変えず、履歴も消しません。Migration（`0033`）の列は `attempt`（1 以上の `INTEGER`、必須）です。
- 閾値（3 回、Window 10、代替 1 回）は暫定値です（要件は具体的な閾値を実装時の選択としています）。[Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md) で暫定値として承認されています（2026-09-25）。`LoopPolicy` のデータなので、後で変えられます。

### 次の行動（Escalation の判断）

`decide_next_action(budget_verdict, loop_verdict, can_escalate=...)` は、次の順で最初に当てはまる規則を使います。

| 条件 | 行動 |
| --- | --- |
| Budget が `EXCEEDED` | `retries` を含めば `FAIL`、それ以外は `WAIT_FOR_USER`（安全な区切りで停止し、人間が上限を上げるか終了する）。Loop の判定にかかわらず、超過を無視しません |
| Loop が `ESCALATE` | `can_escalate` なら `ESCALATE_AGENT`（Codex / Claude など）、なければ `WAIT_FOR_USER` |
| Loop が `TRY_ALTERNATIVE` | `TRY_ALTERNATIVE` |
| それ以外 | `CONTINUE` |

`WAIT_FOR_USER` は PAW-032 の `wait`（`WaitReason.USER`）、`FAIL` は `fail` に対応します（`domain.ACTION_TASK_COMMANDS`）。Command を発行するのは Orchestrator（PAW-034）で、この Module は発行しません。
この対応（`retries` は `FAIL`、他は `WAIT_FOR_USER`、Budget を Loop より優先）も [Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md) で承認されています（2026-09-25）。
Budget 超過のときに Escalation しないのは、使い切った予算をさらに使うためです。`Waiting for Resource` は GPU の Scheduler（PAW-036）の担当で、ここでは使いません。

### 実装の出自

`task_queue.py`、`budget.py`、`loop.py` は、試験を書いた側（Claude）が書いた**参照実装**です。ローカルモデルによる 2 回の実装は、これらの試験を通せませんでした。
`escalation.py`（`decide_next_action`）だけは、ローカルの Qwen3-Coder-30B-A3B が書いたものです。試験を通ったあと、レビューで冗長な部分を整理しました（振る舞いは変えていません）。
試験は実 PostgreSQL に対する並行 Claim の試験を含み、参照実装に対する変異（境界、行ロック、原子性など 32 通り）のうち、実質同じ動作になる 1 つを除く全てを検出することを確認しています。

### 未確定の事項と制限

要件に定めがなく、実装が置いた値・選択です。**[Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md) は 2026-09-25 に Human が承認しました（Approved）。** 数値は暫定値として承認されたもので、後で変えられます。次の項目のうち、未決なのは「Loop 検知の範囲」の担当だけです。

- **Preset の数値。** 上の表は暫定値として承認されています。
- **Loop の閾値。** 3 回、Window 10、代替 1 回は暫定値として承認されています。
- **Loop 検知の範囲。** 検知するのは**失敗の繰り返しだけ**です（`record_failure` が受け取る `error_class` / `step` / `message`）。要件は「同じ Tool Call」「同種の修正」の繰り返しも対象としますが、成功した同じ Tool Call、何も変えない Tool Call、同種の修正の繰り返しは Window に入らず、`TRY_ALTERNATIVE` / `ESCALATE` になりません。今はそれらを `tool_calls` / `steps` / `runtime_seconds` の Budget の上限が止めるだけで、`Unlimited` の Task では止まりません。PAW-033 の受け入れ条件は「repeated failure loop detection」だけで、担当の Issue は要件にも Backlog にもなく**未決**です（入力を持つのは Tool Broker（PAW-031）、Worktree（PAW-035）、判定する Orchestrator（PAW-034）。[Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md) の 3。担当の決定は別途で、2026-09-25 の承認には含まれません）。
- **Unlimited の上限。** 要件は Unlimited に Runtime などの数値の上限を定めていないため、完全に無制限です。暴走を止めるのは Loop 検知と、Operator の Stop Now、Critical safety です。Human は、Unlimited に絶対の上限を設けないことを承認しました（2026-09-25）。上限を設けるなら、値を決める新しい Decision が要ります。
- **飢餓。** Aging がないため、`HIGH` / `NORMAL` が続くと `LOW` が飢えます。Human は、Aging を入れないことを承認しました（2026-09-25）。要件が規則を定めたら追加します。
- **Budget 超過時の行動。** `retries` は `FAIL`、他は `WAIT_FOR_USER`、Escalation より Budget を優先する、という割り当ては、[Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md) で承認されています（2026-09-25）。警告の閾値が要件にないため `WARN` はありません。

制限。

- 量は 0 以上の整数だけです。GPU 時間は整数秒で、`float` は拒否します（呼び出し側が切り上げてください）。
- Queue は `tasks` を変更しません（読むのは `enqueue` の Gate と条件つきの `cancel` だけ。上の Queue の節）。`claim_next` と PAW-032 の `start` を組み合わせるのは PAW-034 です（[実装済み](#dag-agent-orchestrator)）。
- Lease の切れた Entry は、次の `claim_next` が自動で取り直します。実行中の Process を止める処理（`stop_now` など）は含みません。期限を過ぎた Worker の完了報告は拒否されます。
- 優先度の引き上げ、Preset の変更、Queue の一覧は認可付きの操作で、Endpoint と一緒に追加します。
- `start_runtime` は、`BudgetTracker` が Queue を読まないため、呼んだ Worker が Lease を持つかを確認しません。Lease を失った古い Worker が `start_runtime` を呼ぶと、Session を引き継げてしまいます（時間は数え続けるので Budget は回避されませんが、新しい Worker の `stop_runtime` は `StaleRuntimeSessionError` になります）。Lease を持つ Worker だけが呼ぶ規則は、Orchestrator（PAW-034）の責務です（`Orchestrator` は `start_runtime` の直前に Heartbeat で Lease を確かめます）。Tracker が Queue の Entry を確かめる案は採らないことを、[Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md) の 10 で承認しています（2026-09-25。「Lease を持つ Worker だけが呼ぶ」規則は PAW-034 の受け入れ条件に置きます）。
- Migration `0033` の `down_revision` は `0021` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033`）。

## 認可（RBAC / Capability）と Audit

権限の判定は Backend だけが行います。Frontend の表示、Client が送る Header・Query・Body、Prompt、Model の出力は判定の入力になりません。
判定は型付きの入力（`Principal`、`Capability`、`Resource`）だけから決まる純粋関数で、**既定は拒否**です
（[設計](../../docs/SECURITY_RBAC_AUDIT.md)、[Tool 権限](../../docs/SECURITY_TOOL_PERMISSIONS.md)、[Decision 0004](../../docs/decisions/0004-rbac-capability-and-audit-policy.md)）。
呼び出す側は `Authorizer` を使います。判定だけを行う `policy.decide` などは Audit を書かないため、`paw_backend.authz` から公開していません。

**[Decision 0004](../../docs/decisions/0004-rbac-capability-and-audit-policy.md) は、2026-09-25 に Human が承認しました（Approved）。**
この節の Owner / Admin の権限、Agent への委任、Audit Mode、Fail-closed の選択は、承認された方針です。

| 層 | Role | 内容 |
| --- | --- | --- |
| System | Owner / Admin / User | Owner は Admin の全権限を含み、Admin は User の権限を含む。Owner 専用は Admin の追加・削除、Owner 権限の移譲、全体復旧、削除待ち User の復元、Backup 設定 |
| System | System | Backend 内部の Identity。人間はログインできず、Capability を持たない |
| Project | Manager / Contributor / Viewer | Viewer は閲覧、Contributor は Chat・Task・Repository 編集・Agent・PR、Manager は Member・Repository 追加・設定・Agent Policy・Project Memory・Archive / Delete 開始 |

- ID（User、Project、Repository、Agent など）はすべて UUID です。`uuid.UUID` か正規形の文字列（小文字、ハイフン区切り）だけを受け付け、`uuid.UUID` に正規化します。
  Audit には不透明な ID だけが残ります。
- Project の Role は Project ごとです。Manager である Project A の権限は Project B に及びません。
  System Role だけでは所属していない Project を閲覧・利用できません（Owner / Admin が持つ Project の権限は、Archive / Delete 開始などの管理操作だけです）。
- Project の状態（`Resource.project_state`）は必須です。Archived は読み取りと Archive の解除・Delete 開始だけ、Pending deletion は Archive の解除・Delete 開始だけ許可します。
- **Repository の ACL は呼び出す側（Repository の保存を持つ PAW-027 など）が解決して渡します。** Repository の Resource は `Resource.repository(project_id, project_state, repo_acl)` で作ります。
  - `RepoAcl.inherit(repo_id, project_id)`（既定）: Project の Role をそのまま継承します（Viewer は読み取り、Contributor は Repository 編集・Agent・PR、非 Member は不可）。
  - `RepoAcl.override(repo_id, project_id, allowed)`: `allowed`（`RepoPermission` の `read` / `write` / `agent`）だけを残します。`{read}` は read-only、空は access denied です。
    Override は Project の Role を**狭めるだけ**で、広げません（Viewer に `write` を与える Override でも書き込めません）。
  - Capability と Repository の権限の対応: `project.read`・`project.memory.use` は `read`、`project.repo.write`・`project.pr.create` は `write`、`project.task.run`・`project.agent.use` は `agent`。
    これ以外の Capability に Repository を指定した Resource は不正として拒否します。
  - **`repo_id` があるのに ACL がない Resource は拒否します**（`repo_acl_unresolved`）。ACL が不明なときに `inherit` として扱うことはありません。
  - ACL は保存された `(repo_id, project_id)` に結び付いています。Resource の Project や Repository と食い違う ACL は拒否します（`repo_acl_mismatch`）。
    別の Project の Repository を、自分が Member の Project の URL で開いても、その Repository の ACL を借りられません。呼び出す側は `project_id` に URL（と Member 資格）の Project を渡し、ACL は保存済みの行から作ってください。
  - Agent は、User の権限と Grant に加えて、Override がある Repository では `agent` が許可されている必要があります（人間が編集できても、Agent は操作できない設定ができます）。
- 自分のデータ（Chat、Workspace、GitHub、Memory）の Capability は、`Resource.owner_id` が本人のときだけ許可します。Owner でも他の User の Private Data は使えません。
- Project の作成（`project.create`。`Scope.SYSTEM`）と、自分宛ての招待への応答・Project からの退出（`project.invitation.respond`、`project.leave`。`Scope.SELF`）は、User 以上（Owner / Admin / User）が持ち、Agent へ委任できず、Audit Mode は `REQUIRED` です。
  [Decision 0022](../../docs/decisions/0022-project-lifecycle-capabilities.md)（**Approved**、2026-09-26。Decision 0008 の 5 を置き換え、Decision 0004 の委任不可の一覧と `Scope.SELF` の対象を拡張する）に従った、Issue [#82](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/82) の実装です。詳細は [自分の Membership の操作](#自分の-membership-の操作作成招待への応答退出decision-0022)。
- User の Role 変更・削除は `Authorizer.authorize_role_change(actor, target_user_id, target_role, new_role)` で判定します。`target_user_id` は必須です。
  Admin は他の Admin を管理できず（Admin の追加・削除は Owner のみ）、自分自身の Role は誰も変更できません。
  Audit の行は対象の User（`resource_kind="user"`、`resource_id`）を指し、変更前後の Role（`old_role`、`new_role`）を持ちます。
- **Owner の Role は `Authorizer.authorize_ownership_transfer(actor, new_owner_id, new_owner_role)` だけが動かします。**
  Role の変更では Owner に関わる操作を常に拒否します。移譲は 1 回の判定・1 件の Audit で、現在の Owner だけが、自分以外の User か Admin へ行えます
  （新しい Owner を持ち、移譲した人は Admin になる。Owner が 0 人にも 2 人にもならない。呼び出す側が 2 つの変更を 1 つの Transaction で適用します）。
- 判定の全体表は `paw_backend/authz/policy.py` にあり、`tests/test_authz_policy.py` が全 Role × 全 Capability を文字列で列挙して固定しています。

### Endpoint への適用

```python
from paw_backend.authz import Capability, ProjectState, Resource, require_capability


# Workspace 全体の操作
@router.get(
    "/admin/audit",
    dependencies=[Depends(require_capability(Capability.ADMIN_AUDIT_VIEW))],
)
async def audit_log(): ...


# Project の操作: Path Parameter と保存済みの状態から、Backend が Resource を作る（async でもよい）
async def project_of(connection: HTTPConnection) -> Resource:
    project = await load_project(connection.path_params["project_id"])
    return Resource.project(project.id, ProjectState(project.state))


@router.post(
    "/projects/{project_id}/tasks",
    dependencies=[Depends(require_capability(Capability.PROJECT_TASK_RUN, project_of))],
)
async def run_task(project_id: str): ...
```

`require_capability` は `Principal` を返すので、Endpoint の引数で受け取れます。WebSocket の Route にも使えます（Accept 前に閉じます）。
Capability は構築時に検査します（文字列は受け付けません）。Resource を作る関数が例外を出した場合は、500 ではなく拒否（と Audit）になります。
Resource を作る関数は**認証済みの User の Request にだけ**呼びます。認証されていない Request は、Resource を作る前（Project や Repository の状態と ACL を Storage から読む前）に 401 で拒否し、Log の Resource の種類は `unknown` になります（匿名の Client が Database の処理を起こしたり、その停止に巻き込んだりできないようにするためです）。

| 状況 | HTTP | WebSocket |
| --- | --- | --- |
| 認証されていない | 401 `unauthorized` | Close Code 1008 |
| 認証済みだが権限がない（Role 不足、Project の非 Member、他人のデータ、不正な ID、Project の状態） | 403 `forbidden`。Body は固定で、どの規則で拒否したかは含めない | 1008 |
| Audit を書けない Capability で Audit が書けない | 503 `service_unavailable` | 1013 |

`/api/v1` のすべての Route は `require_capability` で守るか、`tests/test_authz_routes.py` の公開一覧に理由付きで載せる必要があります（載せ忘れると Test が失敗します）。守りの有無は Route の**操作（HTTP Method と Path の組、WebSocket は `WEBSOCKET` と Path の組）ごと**に調べます。同じ Path の `GET` を守っても `POST` を守ったことにはならず、公開一覧の `GET` は同じ Path の他の Method を公開しません。

**認証は PAW-022 の Session Cookie です**（[Login / Session / Password Policy](#login--session--password-policy)）。`create_app` は `SessionPrincipalProvider`（Cookie から有効な User の `Principal` を返す）を `install_authz` で組み込み、Cookie が無い Request は 401 です。
Provider は保存済みのデータから `Principal` を作り、Client が申告した Role は使いません。`install_authz` の既定の `UnauthenticatedProvider`（誰も認証しない）は、Provider を渡さない呼び出し（Test）のためだけに残っています。
`/api/v1/events` の 2 つの Endpoint も Session が必要です（`notification.read`、Issue #188）。

### Agent と LLM

Agent の操作は、委任した人間の User の操作として判定します（`Authorizer.authorize_agent_action`）。

- 許可されるのは、**User 本人が許可される** かつ **`AgentGrant` に含まれる** かつ **委任可能（`delegable`）な Capability** の操作だけです（積集合）。
  Grant は権限を狭めるだけで、User の権限を超えることはありません。
- 委任できる Capability は許可リストです（Chat、Workspace、GitHub、Memory の利用と閲覧（`memory.use`、`memory.read`）、PR、Shared Memory の閲覧、Project の閲覧・Chat・Task・Repository 編集・PR・Memory 利用）。
  `CapabilityInfo.delegable` には既定値がなく、Capability を追加するときは必ず決める必要があります。
  Project 設定・Repository 追加・Project Memory 管理を含む管理系、`admin.*`、`owner.*`、`shared_memory.manage` と Shared Memory を変える操作の Capability（`shared_memory.create` など）、Member / Agent Policy / Lifecycle、Project の作成・招待への応答・退出（`project.create`、`project.invitation.respond`、`project.leave`）は Grant に書いてあっても拒否します（自己権限昇格の禁止）。
  **`agent.use` と `project.agent.use`（Agent を起動する操作）も委任できません。** 子 Agent の Grant を親の部分集合として導く仕組み（PAW-032）ができるまで、Agent が自分より強い Agent を作れないようにするためです。
- `AgentGrant.project_ids` は**必須**です。Agent が触れる Project の集合か、明示的な `ALL_PROJECTS` を渡します（既定の「User の全 Project」はありません）。
  Project を限定した Grant は、その外の Resource（個人のデータを含む）に及びません。文字列 1 つを渡すと `TypeError` です。
- User の Principal は**判定のたびに** `PrincipalDirectory` から引き直します。Role を外す、User を削除する、といった変更は Agent の次の操作から効きます。
  Directory が User を返さない、例外を出す、`PAW_DATABASE_TIMEOUT_SECONDS` を超える、別の User を返す、または委任元 ID が正規の UUID でないときは、
  Audit を書いたうえで `delegator_not_active` で拒否します（エラーにはしません）。既定の `NoPrincipalDirectory` は誰も返さないので、User Store ができるまで Agent の操作は許可されません。
  引き直しの期限は、Directory が Cancel にどう反応するかに**依存しません**。引き直しは独立した Task で走らせ、期限まで待ち（`asyncio.wait`）、期限が来たら Cancel を依頼して**その終了を待たずに**拒否します。
  Directory が PostgreSQL の応答しない Query の Cancel 待ち（約 10 秒、または永久）に入っても、Agent の判定は期限内に Audit 付きの拒否になります。期限後に Task が返した値や例外は捨てます（使わず、Log にも出しません）。
  Directory の実装は自分でも Cancel で仕事を止めてください。PostgreSQL を読む実装は、Pool 経由の SQLAlchemy / psycopg 呼び出しではなく `Database.fetch_abortable` を使います（期限で接続の Socket を閉じるので、放棄された引き直しが接続を握り続けません）。
  期限後も終わっていない引き直しは最大 32 件まで許容し、それ以上は新しい引き直しをせずに同じ拒否にします（応答しない Directory に Task を積み上げないため）。
- Agent の判定は、Capability の Audit Mode に関わらず**常に `REQUIRED`** です（許可した読み取りも記録し、記録できなければ拒否します）。
- Grant は Backend が Task の範囲から作ります。保存済みの名前から作るときは境界用の `AgentGrant.from_names` を使い、Model が書いた文字列は使いません。
- 判定 API は `Capability` だけを受け取ります。文字列は（正確な名前でも）解釈せず `unknown_capability` で拒否します。名前から変換するときは `parse_capability` を使います。
  Audit にも入力の文字列は残しません。
- `Decision` は `bool(decision)` が `decision.allowed` です（`if await authorizer.authorize(...)` で拒否を通しません）。

Tool Broker の Capability（read / write / execute / network / credential-use / destructive）と Approval は [Tool Broker / Capability Policy](#tool-broker--capability-policy)（PAW-031）で、ここで決めた権限をさらに狭める方向にだけ働きます。

### Audit Event

判定を `AuditEvent` として `AuditSink` へ渡します。項目は `event_id`、`correlation_id`（Server が Request ごとに生成。同じ Request の判定で共通）、
`occurred_at`（Application の時計）、`actor_id`（人間の User。Agent の操作では委任元）、`actor_role`、`agent_id`、`action`（Capability 名）、
`resource_kind` / `resource_id` / `project_id` / `repo_id` / `repo_acl`（Repository のときだけ `inherit` か `override`）、`decision`（`allow` / `deny`）、`reason`（固定の Reason Code）、
`old_role` / `new_role`（User の Role 変更のときだけ）、
`client_request_id`（Client が送った `X-Request-ID`。検証済みで 64 文字以内だが**偽造できる**ので、Request の識別には使わない）です。
Table は加えて `recorded_at`（Database の時計。INSERT 時に Trigger が `now()` へ上書きするので、INSERT できる Role も指定できない）と、`details`（Migration `0087`、NULL 可の JSONB）を持ちます。Secret、Prompt、本文は持ちません。
`AuditEvent` には `details` がなく、ほとんどの行では NULL です。`details` を使うのは、下の `research.external_send` の行だけです（[Audit の永続化](#audit-の永続化issue-87)）。

**`action` の一覧**（`audit_events` に新しい `action` を足すときは、ここと、必要なら Migration の CHECK 制約に登録します）:

| `action` | 出所 | `reason` の例 |
| --- | --- | --- |
| Capability の値（`project.repo.write`、`shared_memory.delete` など）。存在しない Capability は `unknown` | `Authorizer` の判定（PAW-025）。Shared Memory の変更の完了の行は、同じ `action` で `reason` が `completed`（PAW-046） | `Reason` の値（`granted_by_system_role`、`audit_unavailable` など） |
| `tool.<Tool 名>`、`tool.unknown`、`tool.approval.approve` / `reject` / `revoke` | Tool Broker（PAW-031） | `BrokerReason` の値 |
| `owner.create`、`owner.replace`、`owner.setup_token.issue`、`owner.recovery_token.issue`、`owner.token.revoke`、`owner.token.redeem` | Owner の設定・復旧（PAW-021） | `AuditReason` の値 |
| `research.external_send` | Research Privacy Filter の永続の Sink（Issue [#87](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/87)） | `send_authorized`（`decision` は `allow`。`actor_role` は `system`、`resource_kind` は `research_query`） |

**Audit Mode**（`CAPABILITIES[...].audit`）は Capability ごとに決まり、既定は `REQUIRED` です。

| Mode | 対象 | 記録 | Audit を書けないとき |
| --- | --- | --- | --- |
| `REQUIRED`（既定） | 上記以外のすべて（副作用のある操作、管理系、`admin.audit.view` / `admin.usage.view` も含む） | 許可も拒否も記録する | **許可を拒否に変える**（`audit_unavailable`、HTTP 503）。拒否は拒否のまま |
| `DENIED_ONLY` | 読み取り専用の許可リスト（`project.read`、`shared_memory.read`、`account.read`、`memory.read`、System Health の `system_health.summary.read` と `admin.system_health.view`（Decision 0059、Approved）、Task / PR の一覧の `tasks.list`（Decision 0067、Approved））だけ | 拒否だけを Best Effort で記録し、許可した読み取りは記録しない | 読み取りは止めない |

- **認証されていない Request の拒否は Database に書きません。** 誰でも作れる行になり、Table は削除できないためです。
  代わりに `INFO` の Log（Reason、Action、Resource の種類、`correlation_id`、`client_request_id`。例外の文は含めない）に出します。
- 保存先は `audit_events` Table（Migration `0025`）で、`PostgresAuditSink` が Request の Transaction とは別の短い Transaction で INSERT します。Test 用に `InMemoryAuditSink` があります。
- Audit の Write は `PAW_DATABASE_TIMEOUT_SECONDS` で打ち切り、失敗は Log（例外の型名だけ）に残します。
  Write は接続 Pool を使わず、その 1 文専用の接続（自動 Commit）で行い、期限（と呼び出し側の Cancel、`dispose()`）で**接続の Socket を閉じて**止めます。接続を受け付けたまま応答しない PostgreSQL に対して、Driver がサーバーへ Cancel を依頼して待つ（約 10 秒、または古い libpq では Thread の完了待ち）のを避けるためです（`Database.execute_abortable`、起動時の診断と同じ仕組み）。同時に開く接続は Pool の大きさまでで、空きがなければ待ちますが、空き待ちと実行は**1 つの期限を共有**します（空き待ちに使った分だけ実行に使える時間が減り、1 回の呼び出しが期限を超えることはありません）。接続の枠は Query の Task が**実際に終わるまで**保持します（呼び出しが期限で戻っても、Socket の Shutdown に失敗した、Driver の後始末が終わらない、といった理由で Query がまだ動いていれば、枠は空きません）。そのため、DB の障害中でも専用接続が `PAW_DATABASE_POOL_SIZE` を超えて増えることはなく、次の Audit の Write は枠が空くまで待つか、期限で失敗します（許可は拒否になります）。打ち切られた Write は Commit されたかどうか分かりません（許可は拒否に変わり、Audit 行が残っていることがあります）。
- 保存するのは不透明な UUID だけです。User の削除後の匿名化（`Deleted User`）は、Audit の行を書き換えず、User Store 側で ID と個人の対応を消して行います。

#### 追記専用について保証すること・しないこと

Table には 2 つの防御があります。

1. Trigger が UPDATE、DELETE、TRUNCATE を拒否します（`restrict_violation`。`session_replication_role = replica` でも有効）。
   別の Trigger が INSERT のとき `recorded_at` を Database の時計に上書きします。
2. 権限: `PUBLIC` から全権限を外し、`PAW_APP_DATABASE_ROLE` があればその Role に **INSERT と SELECT だけ**を与えます
   （Role は実在する必要があり、`public` や `pg_*` などは設定の時点で拒否します。`public` を通すと全員が INSERT できてしまうためです）。

| 構成 | 保証 |
| --- | --- |
| Migration を `PAW_MIGRATION_DATABASE_URL`（Owner の Role）で実行し、Application は `PAW_APP_DATABASE_ROLE` の Role で接続する（**推奨**） | Application の Role は行を追加・参照するだけで、UPDATE / DELETE / TRUNCATE、Trigger の無効化・削除、列の変更、Rule の作成、権限の付与ができない。Application の Bug や侵害では履歴を書き換えられない（PostgreSQL 18 の実 DB で Test 済み） |
| 上記の分離をしない（開発の既定。Migration と Application が同じ Role） | **Application の誤った DML から守るだけ。** Owner は Trigger を無効化・削除できる。起動時に WARNING を Log に出す |

どちらの構成でも**守れないもの**: Database の Superuser と Table の Owner（Migration の Role）による改ざん、Database Server や Backup の侵害、
改ざんの検知（Hash Chain などは実装していません）、
**INSERT できる Role による偽の行の追加**（`actor_id`、`decision`、`occurred_at` などを自由に決めて INSERT できる。`recorded_at` だけは Trigger が固定します）。
真の行を書くのは Application だけ、という信頼が前提です。Owner の Role の資格情報は Application に置かないでください。

Application 起動時に一度、接続 User の権限を確認し、**`WARNING`** を Log に出します（起動は止めません。起動時に PostgreSQL に接続できなければ確認しません）。
この確認は専用の接続で実行し、時間切れ・終了・`Database.dispose()` のときは、Server に Query の取消を頼んで待つ代わりに接続の Socket を閉じます。
そのため、接続は受け付けるが Catalog の Query に答えない PostgreSQL でも、終了は `PAW_SHUTDOWN_TIMEOUT_SECONDS` の範囲で完了します。
- Table の Owner か、UPDATE / DELETE / TRUNCATE 権限を持つ（追記専用を Application が外せる）。
- INSERT 権限がない（Audit を書けず、`REQUIRED` の操作がすべて 503 になる）。`PAW_MIGRATION_DATABASE_URL` を設定して `PAW_APP_DATABASE_ROLE` を設定しなかった場合が典型で、
  Migration も、その構成であることを WARNING で Log に出します。

**`downgrade` は Table ごと監査履歴を破棄します。** 開発・Test 用で、本番では実行しないでください。

#### 保存期間・Partition・退避（Issue #86、Migration `0086`）

Issue [#86](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/86) と [Decision 0027](../../docs/decisions/0027-audit-retention-and-partitioning.md)（2026-09-27 に Human が承認）が、
`audit_events` の保存期間・Partition・退避の方針を決める。定期的に呼び出す仕組みは、下の「定期実行（Issue #117）」（[Decision 0031](../../docs/decisions/0031-audit-retention-scheduler.md)、2026-09-28 承認）にある。**運用者が Timer を有効にするまでは、実運用では動かない。**

- `audit_events` を `recorded_at`（Database の時計。Trigger が強制するので単調に増える）で**月ごとの Range Partition** にする。
  Migration `0086` は、既存の Table を `audit_events_p_legacy`（Migration 適用時までの全行、`FOR VALUES FROM (MINVALUE)`）に改名し、その場所に新しい Partition 化された `audit_events` を作る
  （`ATTACH PARTITION` は Metadata だけの操作で、行の再書き込みは起きない）。PK が `(id)` から `(id, recorded_at)` に変わる（PostgreSQL の要求）以外、列・CHECK 制約は変わらない。
- 退避先は、同じ形のもう一つの Partition 親 `audit_events_archive`。「退避」は `DETACH` / `ATTACH`（行のコピーなし）で、`PAW_APP_DATABASE_ROLE` には SELECT だけを与える（INSERT は与えない）。
- `paw_backend/authz/retention/`（`rules.py` が純粋関数、`service.py` の `AuditRetentionService` が唯一 SQL を実行する Store。PAW-046 の Lifecycle / PAW-053 の Privacy Filter と同じ構成）が、
  `ensure_partitions`（先の月の Partition を用意する）・`archive_due_partitions`・`purge_due_partitions`（既定で無効。明示的に設定したときだけ）を提供する。
  退避・削除の操作自体も、既存の `audit_events` に新しい `action`（`audit.retention.partition_created` / `partition_archived` / `partition_purged`）として記録する（列や CHECK 制約は増やさない。Partition 名は `reason` 列に入る）。
- `AuditRetentionService` 自体はスケジューラを持たない。定期実行は下の「定期実行（Issue #117）」の Command と systemd timer が行う。
- `AuditRetentionService` は `PAW_MIGRATION_DATABASE_URL`（Table の Owner）が要る。Partition の作成・退避・削除はいずれも DDL で、`PAW_APP_DATABASE_ROLE` では実行できない。
- 追記専用の Trigger は親に 1 つ定義すれば新しい Partition にも自動で複製されるが、**文レベルの TRUNCATE 拒否 Trigger は複製されない**（PostgreSQL の仕様）。
  `AuditRetentionService` が新しい Partition を作る・受け取るたびに、明示的にこの Trigger を作る。
- `archive_due_partitions` / `purge_due_partitions` は、Policy や呼び出し側の Clock が何であれ、**実際の壁時計が指す暦月の Partition には決して触れない**
  （`recorded_at` は常に Database の実時計であり、この操作自身の Audit 行もそこへ書かれるため）。
- 詳細・未決点・リスクは [Decision 0027](../../docs/decisions/0027-audit-retention-and-partitioning.md) と、`tests/test_retention_rules.py` / `tests/test_retention_postgres.py` を参照。
- **Migration の鎖。** Migration `0086` の `down_revision` は `0071` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087 → 0022 → 0083 → 0043 → 0030 → 0027 → 0071 → 0086`）。`0071`（このPRが分岐した時点の後にmainへ入った#109）と同様、`audit_events` に触れる直前の Revision（`0025`、`0087`）より後であれば足りるため、mainの最新に合わせて並べています。

##### 定期実行（Issue #117）

Issue [#117](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/117) と [Decision 0031](../../docs/decisions/0031-audit-retention-scheduler.md)（2026-09-28 承認。運用者が Unit File を配備し Timer を有効にしてから実運用で動く）。

- `python -m paw_backend.cli audit-retention-run` が 1 回の保守を行う（`paw_backend/authz/retention/runner.py` の `run_scheduled_maintenance`）。
  Advisory Lock を取り（別の実行が進行中なら何もせず終了コード 1）、`ensure_partitions` → `archive_due_partitions` → `purge_due_partitions` を順に実行し（最初の失敗で止める）、
  Live の Partition が翌月末まで途切れずにあるかを確かめ、結果を `audit_events` に 1 行書く（`audit.retention.maintenance_completed`、`reason` は `created=N archived=N purged=N`／
  `audit.retention.maintenance_failed`、`reason` は `<step>:<例外の型>`。`resource_kind` は `audit_retention_run`。Step とは別の Transaction なので、失敗も記録される）。
- 接続は **`PAW_MIGRATION_DATABASE_URL` だけ**（Table の Owner）。`PAW_DATABASE_URL` へは Fallback しない（無ければ終了コード 2）。単一 Role の開発環境では両方に同じ URL を設定する。
- 終了コード: `0` 成功、`1` 拒否（使い方、不正な値、同時実行）、`2` 環境（設定、URL 未設定、Database に到達できない）、`3` 保守の失敗（Step の例外、被覆の不足、結果を Audit に書けない、SIGTERM で打ち切られた）。
  URL・例外の Message は表示しない（型の名前だけ）。
- 各 Step の Transaction は `lock_timeout` を 5 秒にする（`paw_backend/cli/retention.py` の `DDL_LOCK_TIMEOUT_MS`）。`audit_events` の親への DDL が長い読み取り（pg_dump など）の後ろで待つと、
  その間すべての `audit_events` への INSERT が後ろに並ぶため。待ちきれない Step は失敗（`<step>:OperationalError`、終了コード 3）として記録し、翌日の実行がやり直す。
- SIGTERM（systemd の `TimeoutStartSec`・`systemctl stop`）は実行中の Task の取り消しに変え、止まった Step を `<step>:CancelledError` として記録してから終了コード 3 で終わる。
  SIGKILL・電源断などで Process が消えた場合は行が残らない（Lock は PostgreSQL が Connection とともに解放する）。
- Lock 用の Connection が実行中にサーバーに切られた場合（`idle_session_timeout` など）、Lock はそこで外れる。解放の失敗は Log に残すだけで、実行の結果を置き換えない。
- Purge は `--purge-after-days N`（180 以上）を指定したときだけ。`archive_after_days`・`horizon_months` は Decision 0027 の値で固定。
- `python -m paw_backend.cli audit-retention-check [--months-ahead N]`（既定 1）は読み取りだけの確認。被覆が足りなければ終了コード 3。外部の監視から呼べる。
- systemd の Unit File の例は [`deploy/systemd/`](deploy/systemd/)。`paw-audit-retention.timer`（`OnCalendar=daily`、`Persistent=true`）が `paw-audit-retention.service`（oneshot）を起動し、
  0 以外で終わると `OnFailure=` の `paw-audit-retention-failure.service`（`crit` の Journal Entry と `wall`。通知経路は配備ごとに差し替える）が動く。
  `PAW_MIGRATION_DATABASE_URL` は root だけが読める `/etc/paw/audit-retention.env`（`chmod 600`）に置く。cron でも同じ Command を使える。
- **Backend を動かす OS User で実行しない。** この Job は Table の Owner の Credential を持つ。同じ uid の Process は `/proc/<pid>/environ` からそれを読め、
  Job が実行する Code や venv に書き込める User は次の実行に何でもさせられる。例の Unit は専用の `paw-maint`（`useradd --system --no-create-home --shell /usr/sbin/nologin paw-maint`）で動かす。
  `/opt/paw/releases/`（`/opt/paw/current` が指す Release。[Deploy / Update / Rollback](#deploy--update--rollbackpaw-068)）は root が所有し、Backend の User にも `paw-maint` にも書き込ませない（Operator の Credential を Backend の User に読ませないのと同じ規則）。

```bash
# 配備（root。Path と User は配備に合わせて Unit File を直す）
cp apps/backend/deploy/systemd/paw-audit-retention*.{service,timer} /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now paw-audit-retention.timer
systemctl list-timers paw-audit-retention.timer
journalctl -u paw-audit-retention.service
```

- Test: `tests/test_retention_schedule.py`（Database なし。被覆の規則、Fake の Service での Runner、Command の終了コード、Unit File の内容）、
  `tests/test_retention_cli_postgres.py`（実 PostgreSQL。Owner での成功と Audit、冪等性、Lock、別 Process、Owner でない Role での失敗と Audit、`lock_timeout`、Lock の Connection の切断、SIGTERM）。

#### 残っているリスクと既知の制限

- 許可した読み取り（`DENIED_ONLY`。人間の `project.read`、`shared_memory.read`、`memory.read`）は記録しません。誰が何を読んだかは Audit から分かりません（Agent の読み取りは記録します）。
  `memory.read`（自分の Long-term Memory の読み取り。Hybrid Retrieval の `user` Scope）は [Decision 0024](../../docs/decisions/0024-memory-read-capability.md) で足しました。Role は `memory.use` と同じ（User / Admin / Owner。`system` は持たない）で、委任できます。`memory.use`（書き込み・Candidate の提案など）は `REQUIRED` のままです。読める範囲を誤ることへの備えは Audit ではなく、Backend の ACL と Permission Leakage 0 の Test（`test_retrieval_leakage.py`、`test_retrieval_eligibility.py`）です。
- 認証済みの User の拒否は、1 回ごとに 1 行を書きます。この拒否の回数制限はありません（Login の Backoff と Token の Rate Limit は別で、[Login / Session / Password Policy](#login--session--password-policy)）。未認証の拒否は Log だけです。
- 保存期間・Partition・古い行の退避は、上の「保存期間・Partition・退避（Issue #86）」のとおり Decision 0027 は承認済みです。定期実行の仕組み（「定期実行（Issue #117）」）は Decision 0031 が 2026-09-28 に承認済みですが、運用者が Timer を有効にするまで、実運用はまだしません。
- Repository の ACL の保存と解決は呼び出す側（PAW-027 など）の責任です。この Backend は、渡された `RepoAcl` を判定するだけです。
  Override が Project の Role を広げてよいか、User 単位の許可リストを持つかは、要件が定めておらず、Decision 0004 で Human が「狭めるだけ・権限の集合」で承認しました（2026-09-25）。
- `Scope.SELF` の Capability（`chat.use`、`memory.use` など）は `Project` の状態と Member 資格を見ません
  （たとえば Pending deletion の Project の Chat、Member から外された後の Memory）。Project との Member 関係は PAW-026 の `project_members` にありますが、これらの Capability の判定はまだ Member 資格を見ません（[Project CRUD / Membership / Lifecycle](#project-crud--membership--lifecycle)）。
- `tests/test_authz_routes.py` が調べるのは `/api/v1` の Route だけで、FastAPI の内部（`effective_route_contexts`）に依存します。Method の一覧を持たない Route（`Mount` など）は Method `*` の 1 操作として報告し、見逃しません。
- `create_app` は PAW-022 の `SessionPrincipalProvider` と `DatabasePrincipalDirectory` を組み込みます（Session Cookie が無い Request は 401）。
- 重要操作の Step-up 認証の Audit は、PAW-023 が追加しました（`auth.passkey.authenticate`、`auth.passkey.register`、`auth.passkey.revoke`。[Passkey / Step-up](#passkey--step-up)）。
- Migration の鎖は `0001 → 0025 → 0032 → 0040 → 0021` です（`0021` の Revision ID は Issue 番号で、鎖の順序ではありません。統合時に並びを確認します）。

## Owner の初期設定と復旧

[PAW-021](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/18) で実装しました。設計は [要件](../../REQUIREMENTS.md)（Owner、Passkey Policy、Login / Session、全 Passkey を失った Owner は Ubuntu の sudo 経由で復旧）と
[SECURITY_RBAC_AUDIT](../../docs/SECURITY_RBAC_AUDIT.md) に従い、判断が要った点は [Decision 0005（Approved。2026-09-25）](../../docs/decisions/0005-owner-setup-and-recovery.md) にまとめています。

**最初の Owner は Server 上のコマンドでだけ作れます。** 最初に Web へ来た人が Owner になることはありません。

- Web にも HTTP API にも Owner を作る・復旧する経路はありません。`tests/test_owner_no_web_path.py` が、Route の名前、よくある URL、そして **Import Graph 全体**（Helper Module を経由しても、`paw_backend.cli` と `paw_backend.identity` 以外が Operator 側の `paw_backend.identity.operator` を Import または名指ししていないこと）を固定しています。
- Web 側が使う `TokenRedeemer` は Token を**使う**ことしかできません。Owner の作成と Token の発行は Operator 側の `OwnerOperator`（`identity/operator.py`）だけで、Web の Database Role には Token を作る権限もありません（下記「Database の Role」）。
- 管理コマンド `python -m paw_backend.cli` は Backend の Package の一部で、Server 上で Operator の DB の認証情報を使って実行します。
  [`apps/cli/`](../cli/README.md) の Client は Backend の公開 HTTP API だけを呼ぶため、**最初の Owner を作れず**、復旧もできません（HTTP API に該当する経路がないためです）。
- コマンドが作るのは Owner の行（`invited`、認証情報なし）と 1 回限りの Token だけです。Password の設定は Token を受け取る Web 側（PAW-022 の `POST /api/v1/auth/token/redeem`）が、Passkey の登録は PAW-023 が行います。

### 手順

前提: `alembic upgrade head` を適用済みで、Operator の Role を作成し（[下記](#database-の-role)）、その接続先を `PAW_OPERATOR_DATABASE_URL` として読める OS User でその Server にログインしていること。
`owner-recover` は **root（Ubuntu の `sudo`）で実行**してください。root でない Process は拒否されます（`owner-setup` は OS User を確認しません）。root かどうかは、Service（`OwnerOperator.recover_owner`）が**自分の Process の実効 uid（`os.geteuid()`）を自分で読んで**決めます。呼び出し側から uid や `OperatorIdentity` を渡す引数はなく、Library として呼ぶ非 root の Process が root を名乗ることはできません。`PAW_OPERATOR_DATABASE_URL` を書いた環境変数のファイルは、root だけが読める権限にしてください（Backend を動かす User には読ませません。読めると、Web 側の侵害で Owner の Token を作れます）。

```bash
# 初回。login name は小文字の英数字と . _ - （3〜64 文字。大文字は小文字へ、全角は半角へ正規化する）
python -m paw_backend.cli owner-setup --login-name tomoki
```

- **stdout に Token だけが 1 行**出ます（`pawst1.<Token ID>.<Secret>`）。stderr に owner_id、login name、実行した Process の uid（`operator uid=... sudo_uid=...`）、有効期限が出ます。Token は**この 1 回しか表示されません**（保存しないため再表示できません）。
  端末のスクロールバックの記録、`tee`、CI の Log、`script` に Token を残さないでください。`TOKEN=$(...)` のように取り込めますが、Shell の履歴やプロセス一覧に出さないでください（Token は引数ではなく出力です）。
- Token は Web の Setup 画面（`/setup`。[Web の README](../web/README.md#token-の受け取りsetupissue-262)、Issue #262）で受け取り、画面が `POST /api/v1/auth/token/redeem` へ渡します。stderr に画面の URL の形 `https://<this server>/setup#<token>` が出ます（`<token>` を stdout の Token に置き換えて開く。Fragment は Server へ送られません。Token は stderr には出ません）。`/setup` を開いて Token を貼り付けても同じです。新しい Password は 2 回入力し、規則（10 文字以上、よくある Password でない、Login 名を含まない）は画面に先に出ます。**有効期間は既定で 30 分**（`PAW_SETUP_TOKEN_TTL_SECONDS`。上限 4 時間）、使えるのは 1 回だけです。設定してもサインインはされません。設定した Password でサインインし、Owner は続けて Passkey を登録します。
- Owner は Passkey が必須です（`users.passkey_required = true`）。Passkey の要求の強制は PAW-023 が実装しました（Session の Gate。強制は `auth_policy` が決め、この列は見ません。[Passkey / Step-up](#passkey--step-up)）。

```bash
# Owner が全 Passkey / 端末を失った、または Token を失ったとき
python -m paw_backend.cli owner-recover --confirm-owner-recovery
```

- `owner-recover` は既存の Owner に**新しい Recovery Token を発行**し、その Owner の未使用の Token（Setup / Recovery）をすべて無効にします。確認フラグ `--confirm-owner-recovery` がないと何もしません。
- **Token を失った場合**（Setup の直後を含む）: `owner-setup` はもう実行できません（Owner が存在するため拒否され、終了コードは 1）。`owner-recover` を実行してください。古い Token は使えなくなります。
- **Token の有効期限が切れた場合**、**試行回数を使い切った場合**（下記）も同じです。
- **Token を表示できなかった場合**（終了コード 3、下記）も、`owner-recover` で新しい Token を発行します。
- **Owner のアカウントが削除待ち（`pending_deletion`）または削除済み（`deleted`）の場合**: `owner-setup` も `owner-recover` も、実際の状態を報告して拒否します（終了コード 1）。
  `owner-setup --login-name <新しい名前> --replace-non-live-owner` を明示すると、古いアカウントを一般の `user` に降格し（状態とデータはそのまま）、その Token を無効にして、新しい Owner を作ります。1 つの Transaction で、`owner.replace` を含めて Audit に残ります。**生きている Owner（`invited` / `active`）は、このフラグを付けても置き換えません。**
- Recovery Token で Owner を復旧する Web 側は、既存の全 Session と現在の Password を無効にします（PAW-022 で実装済み）。既存の Passkey は PAW-023 が無効にします（下記「PAW-022 / PAW-023 との接続」）。

| 終了コード | 意味 |
| --- | --- |
| `0` | 成功。Token は stdout に出た |
| `1` | 拒否・不正: 生きている Owner が既にいる（`owner-setup`）、Owner が削除待ち・削除済み、復旧する Owner がいない、login name が不正または使用済み、確認フラグなし、引数の誤り |
| `2` | 環境のエラー: 設定が不正、接続先が未設定、DB に接続できない・Migration 未適用・権限不足（Web の Role で実行した場合を含む）、Audit を書けない（この場合は何も変更しない） |
| `3` | **変更は行われ Audit にも残ったが、Token を stdout へ書けなかった**（stdout が閉じている、Pipe が切れた、Disk が満杯）。Token は失われたので `owner-recover --confirm-owner-recovery` を実行する |

- **DB の接続先は設定からだけ読み、引数では受け取りません**（`--database-url` は使えず、誤って渡された値も表示しません）。`PAW_OPERATOR_DATABASE_URL`（Owner の Token を作れる Role）を使い、**未設定のときだけ** `PAW_DATABASE_URL` に戻ります。
  戻った場合は、Web の Application が同じ Role で動いているなら Application も Token を作れることになるため、stderr に警告を出します。`PAW_MIGRATION_DATABASE_URL` は使いません。
- 出力するのは Token（stdout に 1 回）と、ID、有効期限、Operator の uid、対処の案内だけです。Token 以外の Secret は出さず、例外のメッセージは出さず（型名だけ）、traceback も出しません。
- `--json` はありません（Token を出す必要があり、Token を含まない JSON は目的に役立たないため）。
- Token の書き込みが失敗したとき、Python が終了時に stdout を再度 Flush して警告を出し、終了コードを 120 に変えることがあります。それを避けるため、書き込みに失敗した stdout は `/dev/null` へ向け直します。

### Database の Role

Token の行を **INSERT できる Role は、Owner を乗っ取れます**（自分で Salt と HMAC を計算した行を入れて `redeem` すればよいため）。そのため、Migration `0021` は Role を 2 つに分けます（Audit の Table の分離と同じ考え方で、[追記専用について](#追記専用について保証すること・しないこと)も参照）。

| Role（設定） | 誰が使うか | 与える権限 |
| --- | --- | --- |
| Web（`PAW_APP_DATABASE_ROLE`） | Web の Application（PAW-022 の `TokenRedeemer`） | `users` と `setup_tokens` の SELECT。`users.updated_at` の UPDATE（`SELECT ... FOR UPDATE` の行 Lock に UPDATE 権限が要るため）。`setup_tokens` の `attempts`、`used_at`、`locked_at` の UPDATE。**INSERT も DELETE も、Role・Salt・Hash・期限・`revoked_at` の UPDATE も与えない** |
| Operator（`PAW_OPERATOR_DATABASE_ROLE`） | 管理コマンド（`PAW_OPERATOR_DATABASE_URL`） | `users` と `setup_tokens` の SELECT と INSERT。`users.system_role`、`users.updated_at`、`setup_tokens.revoked_at` の UPDATE。`audit_events` の INSERT（Audit を書くため。Table がある場合だけ）。**DELETE も、Token の消費・Hash の更新もできない** |

- Web の Role の権限は、規則どおり `grant_app_privileges`（`users` は SELECT と `updated_at` の列 UPDATE、`setup_tokens` は SELECT と 3 列の UPDATE）で与えます。Operator の Role は別の Role なので、`0021` が自分で与え、Role 名は同じ `validate_role_name` で検証し、同じ方法で Quote します。`grant_app_privileges` は先に `REVOKE ALL ... FROM PUBLIC` を実行しますが、名前を指定した Role への `GRANT`（Operator の `audit_events` への INSERT を含む）には影響しません。
- `setup_tokens` の Trigger（`tr_setup_tokens_guard_update`）が、**どの Role に対しても**、行を Token の寿命に必要な変更だけにします。Salt・Hash・期限・`user_id`・`purpose`・`audit_ref`・`issued_by_*` は変更できず、`used_at` / `revoked_at` / `locked_at` は 1 回設定したら戻せず、`attempts` は減らせません（使用済みの Token を復活させたり、試行を巻き戻したりできない）。
- Application の起動時に、接続 User が Token を作れる、または Role を変えられる場合は **`WARNING`** を Log に出します（Role 名も接続文字列も出しません。起動は止めません）。
  1 つの Role で動かす開発の構成（`PAW_OPERATOR_DATABASE_URL` を設定しない）では、この警告が出ます。
- Web と Operator を同じ Role にすると、Migration が警告を出します。Role が存在しない場合は Migration が失敗します。`PAW_OPERATOR_DATABASE_ROLE` を設定せずに `PAW_MIGRATION_DATABASE_URL` を設定した場合も警告し、その構成では Schema の Owner の Role で管理コマンドを動かします。
- Operator の `audit_events` への INSERT の権限は、`audit_events`（Migration `0025`）がある場合だけ与えます。統合後に `0021` が `0025` より前に来る場合は、`0025` の後で `GRANT INSERT ON audit_events TO <operator role>` を実行してください。

**守れないもの**: Schema の Owner の Role と Superuser は何でもできます。Web の Role は、未使用の Token を使用済みにしたり（`used_at`）試行を使い切らせたり（`attempts`）できます。Owner が Token を使えなくなる可用性の問題で、乗っ取りではなく、Operator の `owner-recover` で回復します。
PAW-022 が Password と Session の Table を追加した（Application はそれを書けなければならないため）ので、**Application が侵害されれば、Owner の認証情報をそこで変えられる可能性は残ります**。この分離が塞ぐのは Token の偽造による乗っ取りで、それ以外の経路は PAW-023 の Step-up などで守る必要があります。

### Token

- 形式は `pawst1.<Token ID>.<Secret>`。Secret は OS の CSPRNG（`secrets`）の **32 byte（256 bit）**です。**Token ID は検索用の鍵**で、Token の一部なので、知っている人は Token の試行を使い切らせられます。そのため **Token ID は Audit にも Log にも書きません**（下記）。
- DB には **Token を保存しません**。Token ごとの乱数 Salt を鍵にした HMAC-SHA256 だけを保存します（Secret が高 Entropy のため、Password 用の遅い Hash は不要です）。比較は `hmac.compare_digest`（定数時間）です。
  Token は `IssuedToken`（`repr` に出ない）以外の場所に存在せず、Log、DB の行、Audit のどこにも入りません（Test が SQL の Log と全 Table の行を検査します）。
- 各 Token は、Token ID とは無関係な乱数の **`audit_ref`**（UUID）も持ちます。Audit の Event と Log は Token をこの値だけで呼び、`audit_ref` を検索の鍵として受け付ける処理はありません。Audit を読める Admin が `audit_ref` を知っても、Token を使うことも試行を使い切らせることもできません（Test 済み）。
- **1 回限り**。消費は `UPDATE ... WHERE used_at IS NULL AND revoked_at IS NULL AND expires_at > <その文が行を判定する瞬間>` の 1 文で行うため、同時に 2 回使っても片方だけが成功します（その前に Token の行を `SELECT ... FOR UPDATE` で Lock するので、この文が行を待つことはありません）。
  1 人の User について、未使用で無効になっていない Token は最大 1 つです（Partial Unique Index）。新しく発行すると、古い Token は先に無効にされます（`owner-recover`）。
- **有効期限**は `PAW_SETUP_TOKEN_TTL_SECONDS`（既定 1800、60〜**14400**）。期限ちょうどの時刻は無効です。既定値は暫定値として承認されたもの（Decision 0005）で、設定で変えられます。
  期限は**消費の瞬間**に判定します（Decision 0005 の 10。承認済み）。`redeem` は開始時に 1 度判定し（期限切れの Token は Owner の行 Lock を待ちません）、Owner の `users` 行、続けて Token の行を `FOR UPDATE` で Lock した**後**に Clock を読み、消費する 1 文の中で判定し直します。別の Transaction が Owner の行や Token の行を Lock している間に待たされても、待っている間に期限が切れた Token は使用済みになりません（拒否は同じ `SetupTokenRejectedError`、Audit は deny `token_expired`。Lock を待つ間に使用済み・無効化済みになった Token は `token_unavailable`）。Token の行を先に Lock するのは、待つ `UPDATE` が、持ち主が行を変えずに手放したとき、待つ前に評価した期限の条件を評価し直さずに続行しうるためです（Test は、Token の行を別の Transaction が持つ間に期限を過ぎさせ、その Token が消費されないこと、期限内なら待った後の時刻が `used_at` に入ることを確かめます。待ちは `pg_stat_activity` と `pg_blocking_pids` で確認します）。
  その文は、この Process の Clock（Lock を得た後に読み直した値。Test が動かす時計）と DB の `clock_timestamp()`（`now()` は Transaction の開始時刻なので使いません）の**新しいほう**を「現在」とします。どちらか一方が期限を過ぎたと言えば期限切れで、Clock がずれていても Token の寿命が**短くなる**側にしか働きません（Test は、止まった Process Clock でも DB の Clock だけで拒否されることを確かめます）。`used_at` は Process の Clock で、Lock を得た後の時刻を記録します。
  **発行する側も、寿命は保存の瞬間から数えます**（Decision 0005 の 10）。`owner-recover` と `owner-setup --replace-non-live-owner` は Owner の行を Lock する間、別の Transaction に待たされることがあります。Process の Clock は Lock を得た**後**に読み（旧 Token の行も先に Lock してから読み直し、その値を旧 Token の `revoked_at`、旧 Owner の降格、新 User の時刻に使います）、Token の `created_at` / `expires_at` と表示する `IssuedToken.expires_at` は、待ちうる文（旧 Token の無効化、新 Owner の INSERT）がすべて終わった後にもう一度読んだ値から決めます。待ちが TTL を超えても、表示された Token には TTL の全体が残ります（Test は、Owner の行・旧 Token の行・競合する Owner の INSERT を別の Transaction が持つ間に発行し、Clock を TTL 以上進めてから解放します。`pg_stat_activity` で待ちを確認します）。最初の `owner-setup` の新 User の `created_at` だけは、競合する INSERT を待つ前の時刻のままです（記録用で、Token の寿命には関わりません）。
- **試行の上限**は Token ごとに `PAW_SETUP_TOKEN_MAX_ATTEMPTS`（既定 5、1〜20。暫定値として承認済みで、設定で変えられます）です。試行は Secret を比較する**前に**予約して Commit するため、同時に大量の Request が来ても比較は上限回までしか行われません。
  上限を使い切る試行が **`setup_tokens.locked_at` を記録**し、その Token は正しい Token でも二度と使えません。**設定を後から大きくしても再び開くことはありません**（Test 済み）。`owner-recover` で新しい Token を発行してください。
- **失敗はすべて同じ失敗**です。`SetupTokenRejectedError`（固定の Message）は、Token が間違い・未知・形式不正・期限切れ・使用済み・無効化済み・試行上限超過・Owner でなくなった User のどれでも同じで、Message にも Cause にも違いがありません。
  Secret の比較、HMAC の計算、試行の予約のための DB 往復は、形式不正・未知の Token でも同じ回数行います（Test が回数を検査します）。理由は Audit にだけ残ります。

### Audit

すべての操作を、既存の `AuditSink`（PAW-025）へ ID と列挙値だけで記録します。Login name、Token、Token ID、Secret は入りません。Token は `audit_ref` で呼びます（`resource_kind=setup_token`）。CLI の操作の `actor_role` は `system`、`actor_id` は空です。

| `action` | `decision` / `reason` | 内容 |
| --- | --- | --- |
| `owner.create` | allow `created`（`new_role=owner`）/ deny `owner_exists`、`owner_not_live`、`login_name_taken` | Owner の作成 |
| `owner.replace` | allow `replaced`（`old_role=owner`、`new_role=user`） | 削除待ち・削除済みの Owner の降格（`--replace-non-live-owner`） |
| `owner.setup_token.issue` | allow `issued` | Setup Token の発行 |
| `owner.recovery_token.issue` | allow `issued` / deny `owner_missing`、`owner_not_live`、`not_privileged` | Recovery Token の発行 |
| `owner.token.revoke` | allow `superseded` | 復旧・置き換えで無効にした未使用の Token（1 つにつき 1 行） |
| `owner.token.redeem` | allow `redeemed`（`actor_id` は Owner）/ deny `token_mismatch`、`token_expired`、`token_used`、`token_revoked`、`token_unavailable`、`user_not_eligible`、`attempts_exhausted` | Token の使用と失敗 |

- **実行した人**: PAW-025 の `AuditEvent` には ID 以外の自由な項目がないため、Operator の uid と `SUDO_UID` は **Token の行**（`setup_tokens.issued_by_uid`、`issued_by_sudo_uid`）に数値で記録し、Audit の Event の `resource_id`（`audit_ref`）から Join できます。stderr にも出します。`SUDO_UID` は環境変数で、sudo が設定する**手掛かりであり、本人確認ではありません**。書式が不正な値は保存も表示もしません。
  **`owner-recover` は root でなければ拒否します**（要件は Ubuntu の `sudo` 経由の Recovery です）。Service 自身が、動いている Process の実効 uid が 0 であることだけを見て（呼び出し側が渡した値は信用しません。`recover_owner` にも `setup_owner` にも Identity を渡す引数はありません）、`SUDO_UID` は認可に使いません（誰でも設定できる環境変数のため）。Token の行に記録する uid と `SUDO_UID` も、この同じ読み取りの値です（`IssuedToken.operator` に入り、stderr の表示もこれです）。Test は `os.geteuid` を差し替えて Process の uid を変えます（`tests/identity_support.py` の `running_as`）。Production のコードにその手段はありません。拒否は Audit に `owner.recovery_token.issue` / deny / `not_privileged` として残り、何も変更しません。`owner-setup` は OS User を確認しません（Decision 0005 で、確認を付けないことを承認済みです）。Audit には専用の項目を足さず、Token の行との Join で調べる方式のままです（同じく承認済みで、必要が分かれば新しい Decision で扱います）。
- **失敗した使用の Audit 行は Token ごとに最大 `max_attempts + 1` 行**です（予約した試行ごとに 1 行と、Token を Lock した試行の `attempts_exhausted` 1 行）。Lock 後の試行は Audit に書かず、Log に固定の 1 行を出すだけです。
- **未知の Token ID と形式不正の Token は DB に書かず**、Log に固定の 1 行（Token も ID も含まない）だけです。誰でも作れる行になり、Audit の Table は削除できないためです（PAW-025 の未認証の拒否と同じ方針）。
- **Fail-closed**: 発行・使用・置き換えの Audit は DB の Transaction が Commit される**前**に書きます。書けなければ Transaction を戻し、Token は作られず、消費されず、表示もされません（終了コード 2）。
  Audit の後で Commit が失敗した場合は、起きていない操作の Audit 行が残り得ます（Token は表示されません）。拒否の Audit は Best Effort で、書けなくても拒否のままです。

### PAW-022 / PAW-023 との接続

`paw_backend.identity.TokenRedeemer` が Web 側に使わせる API です（`paw_backend.identity` の `__init__` は Operator 側を Import しません）。HTTP の Endpoint はこの Issue（PAW-021）では追加せず、PAW-022 が `POST /api/v1/auth/token/redeem` を追加しました（[Owner の Token](#owner-の-tokensetup--recovery)）。

```python
redeemer = TokenRedeemer.from_settings(settings, database, PostgresAuditSink(database))


async def set_credentials(
    session: AsyncSession, redemption: Redemption
) -> (
    None
): ...  # 同じ Transaction で Password を設定し、users.status を active にする、など


redemption = await redeemer.redeem(token_from_request, apply=set_credentials)
# Redemption: user_id, audit_ref, purpose (setup / recovery), user_status, passkey_required
```

- `redeem` は Token を消費し、`apply` を**同じ Transaction の中で**実行してから Commit します。`apply` が例外を出すと全体を Rollback し（Token は消費されず、例外はそのまま伝わります）、消費と Password の設定は 1 つの単位になります。
  ただし試行の予約は先に Commit されるため、入力の検証は `redeem` の前に行ってください。
- `apply` に渡す Session は **Commit・Rollback・Close をしてはいけません**。Commit は Session の Event で拒否し、Rollback と Close は `apply` の後で Token の消費が残っているかを確かめて検出し、いずれも `RedeemHookError` で全体を Rollback します（Audit との整合が崩れるため）。Raw SQL の `COMMIT` や Session から取り出した Connection での Commit は止められません。`apply` は信頼する Code で、この検査は間違いを見つけるためのものです。
- `apply` の間は Owner の `users` 行と Token の行を Lock（`SELECT ... FOR UPDATE`）したままなので、時間のかかる処理（外部への通信など）は入れないでください。他の `redeem` や `owner-recover` は、その間待たされます（Test 済み）。
- `redeem` は User を作らず、`users.status` を変えず、Session も作りません。`invited` から `active` への移行、Password、Session は PAW-022、Passkey は PAW-023 の責務です。
- **Recovery の Contract**（要件: 全 Passkey / 端末を失った Owner の復旧、Owner Recovery では既存 Session を全失効）: `purpose` が `recovery` の `apply` は、同じ Transaction で **既存の全 Session を失効させ、現在の Password を無効にして新しい Password を設定させ（または再設定を必須にし）、既存の Passkey をすべて失効させて（または再登録を必須にして）**ください。
  復旧が必要な状況は、認証情報が盗まれた可能性を含むためです。Passkey が必須（`passkey_required`）の Owner に、Passkey が 1 つも登録されていないまま通常の操作を許してはいけません。この Contract は Code では強制できないため、PAW-022 / PAW-023 の受け入れ条件でした。PAW-023 は、Token の受け取りと同じ Transaction で全 Passkey を失効し（`credential_invalidators`）、次の Sign-in を登録だけができる Session（Gate）にして、これを満たしました。
- Web の Endpoint は誰でも呼べる**公開 Route**になるため、`tests/test_authz_routes.py` の `PUBLIC_ROUTES` に理由付きで載せ、**Client（接続元）単位と全体の Rate Limit** を付けてください。
  上限は Token ごとにしか効かず、未知の Token ID への試行は数える相手がありません。
- **Passkey の必須化**: `users.passkey_required` は Owner と Admin では DB の CHECK 制約で `false` にできず、`Redemption.passkey_required` も `true` です。
- Owner は DB の Partial Unique Index で 1 人に制限されます。Ownership の移譲（`Authorizer.authorize_ownership_transfer`）は、同じ Transaction で先に旧 Owner を降格してから新しい Owner にしてください。

### `users` と `setup_tokens`

`users`: `id`（UUID）、`login_name`（正規化済み・一意）、`system_role`（`owner` / `admin` / `user`。`system` は人間の User ではなく行を持たない）、
`status`（`invited` / `active` / `pending_deletion` / `deleted`。要件の User Lifecycle）、`passkey_required`、`created_at`、`updated_at`。
**Password の Hash、Session、Passkey の列はありません**（PAW-022 が別の Table `password_credentials`、`auth_sessions` などを追加しました。Passkey は PAW-023 が追加します）。
`setup_tokens`: `id`（Token ID、検索用の鍵）、`audit_ref`（Audit と Log での呼び名、一意）、`user_id`（`users` への外部キー、`ON DELETE CASCADE`）、`purpose`（`setup` / `recovery`）、`salt`、`secret_hash`、`created_at`、`expires_at`、`used_at`、`revoked_at`、`attempts`、`locked_at`、`issued_by_uid`、`issued_by_sudo_uid`。
列挙値と制約（login name の形式を含む）は DB の CHECK 制約でも強制します。

Login name は小文字の ASCII 英数字と `.` `_` `-` だけ（3〜64 文字、先頭と末尾は英数字）です。Unicode の互換形（全角など）は NFKC で正規化し、それ以外の文字は受け付けません。
紛らわしい文字を避けるための規則で、ASCII のみとすることを Human が承認しました（[Decision 0005](../../docs/decisions/0005-owner-setup-and-recovery.md)、2026-09-25）。変えるには Migration が要ります。

**`downgrade` は `users` と `setup_tokens` を Table ごと破棄します。Owner を含む全 User と全 Token が失われます。** 開発・Test 用で、本番では実行しないでください。

### 既知の制限

- Token ID を知っている人は、試行を使い切らせて正規の使用を妨げられます（Token ID は Token の一部で、通常は Token を知る人しか持ちません。Audit と Log には書かないため、Audit を読める人は知りません）。回復は `owner-recover` です。
- 比較と DB 往復の回数は全経路で同じですが、**時間そのものは揃えていません**。既存の Token に対する失敗だけは Audit の INSERT が加わるため僅かに長く、これを観測できるのは Token ID を知る人だけです。
- **Rate Limit は Token ごとの試行の上限だけです。** 接続元ごと・全体の Limit は PAW-022 の Endpoint（`POST /api/v1/auth/token/redeem`）が実装しました（[Login と Backoff](#login-と-backoff)）。
- 実行した OS User は Token の行に uid として残ります。`owner-recover` は実効 uid が 0 でなければ拒否しますが、`SUDO_UID` は手掛かりにすぎません。この確認は、DB の認証情報を持つ Process が誤って実行することを防ぐもので、境界そのものではありません（境界は認証情報のファイルの権限）。同じ Process の中の Code は `os.geteuid` の差し替えも DB への直接の書き込みもできるため、Service の確認は Library として呼ばれる場合の**誤用と Identity の偽装の防止**であり、悪意ある Code への防御ではありません。root の Process や、User Namespace の中の uid 0 は通ります。Container で root 以外として実行する構成では Recovery できません。
- 発行・使用の成功時は Transaction と Audit のために接続を 2 本同時に使います（Pool の既定は 5）。失敗の経路は同時に持ちません。
- Token の Web 側での Password・Session の扱い（Recovery の Contract）は PAW-022 が実装しました。Passkey の失効は PAW-023 が実装しました。この Issue の範囲は Token の発行・使用・失効と Audit までです。

## Login / Session / Password Policy

[PAW-022](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/19) で実装しました（`paw_backend/auth/`、Migration `0022`、`api/v1/auth.py`）。
**数値と選択（Argon2id の Parameter、Backoff の段階、Session の寿命、Cookie の属性、Rate Limit、Password の規則、Audit に残す項目）は [Decision 0015](../../docs/decisions/0015-login-session-password-policy.md)（Approved。2026-09-26 に Human が承認）に、各点の判断と根拠をまとめています。**
値は設定（`PAW_` の環境変数）または定数で、承認で変わっても Schema は変わりません（Migration は不要）。
Passkey の登録・認証・強制と Step-up の Passkey は PAW-023 で実装しました（[Passkey / Step-up](#passkey--step-up)。この Issue は差し込み口だけを用意していました）。

### Endpoint

`/api/v1/auth` 以下。誤りの Response は共通の形式（`error.code`）です。

| Endpoint | 認可 | 内容 |
| --- | --- | --- |
| `POST /login` | 公開（`tests/test_authz_routes.py` の公開一覧に理由つき） | Login name と Password（と `remember_me`、`device_name`）で Session を始める。Cookie を設定する |
| `POST /token/redeem` | 公開（同上） | Owner の Setup / Recovery Token、または Admin・User の 1 回限りの Password 再設定 Token（#108）と新しい Password を受け取る |
| `GET /session` | `account.read` | 現在の Session、User、`auth`（Passkey の要求、Step-up の状態） |
| `GET /sessions` | `account.read` | 自分の端末（有効な Session）の一覧。最終利用日時つき |
| `POST /logout` | `account.manage` | 現在の Session を終える。Cookie を消す |
| `DELETE /sessions/{id}` | `account.manage` | 自分の別の端末を Logout する（他人の Session、存在しない ID は 404） |
| `POST /sessions/revoke-others` | `account.manage` | 他のすべての端末を Logout する |
| `POST /password/change` | `account.manage` | 現在の Password で本人確認して変更する（`revoke_other_sessions` で他の端末を Logout） |
| `POST /step-up` | `account.manage` | **Password を**再入力して Step-up する（Session ID を作り直す。Passkey の Step-up は `/auth/passkeys/authenticate/*`） |
| `POST /users/{id}/unlock` | `admin.users.manage` | Login の Lock を解除する（Admin は User だけ、Admin と Owner は Owner だけ）。**直近の Passkey の Step-up が要る**（PAW-023） |
| `POST /users/{id}/passkeys/reset` | `admin.users.manage` | 他の Account の Passkey をすべて失効し、Session をすべて終え、Password を消して 1 回限りの Password 再設定 Token を発行する（Owner は Admin と User、Admin は User だけ。Owner と自分自身は対象外）。**直近の Passkey の Step-up が要る**（#108。[他の Account の Passkey の Reset](#他の-account-の-passkey-の-reset108)） |
| `GET /policy` | `admin.auth_policy.view`（Admin、Owner） | Workspace の認証 Policy |
| `PUT /policy` | `owner.auth_policy.manage`（**Owner だけ**） | Policy を変える（`expected_version` と直近の **Passkey の** Step-up が要る。Passkey を設定した環境で使える） |

| 状態 | Code |
| --- | --- |
| Login の失敗（誤り・存在しない名前・Login できない Account、すべて同じ応答） | 401 `invalid_credentials`（変更や Step-up の Password の誤りは 403） |
| Lock 中 | 429 `rate_limited` と `Retry-After`（秒） |
| Password が Policy を満たさない | 422 `password_policy`（Message に規則の Code だけ。入力は返さない） |
| Token が受け付けられない（すべて同じ応答） | 400 `invalid_token` |
| 別の Origin からの状態を変える Request | 403 `forbidden_origin` |
| Policy の変更に Step-up がない / Step-up が Password だけ / Version が古い | 403 `step_up_required` / 403 `step_up_method_insufficient` / 409 `version_conflict` |
| DB・Audit・Hash の計算が使えない | 503 `service_unavailable`（何も変更されず、認証されない） |

未知の Field、型違い（`"remember_me": "yes"`、数値の Password）、長すぎる入力は 422 です（入力は返しません）。

**Login・Password の変更・Step-up は、変更が Commit された後に Cookie を先に応答へ設定します。** その後の Session の説明の読み取り（Policy の Query など）が失敗しても、応答は 503 にならず、**200 で `auth: null`**（`user` と `session` は変更の結果から作ります）を返し、新しい Cookie を必ず渡します（Rotation の後は古い Cookie が既に効かないので、失うと Logout されたうえ変更は失敗したと伝えてしまうため）。`auth` は `GET /session` で読めます。失敗は型名だけを Log に残します。Commit 自体が期限で中断された場合（Socket を閉じた場合）は結果が分からず、その応答には Cookie がありません（`Database.run_abortable` の限界）。

### Session Cookie から Principal へ

`SessionPrincipalProvider`（`auth/principals.py`）が、`authz/deps.py` の `PrincipalProvider` の実体です。`create_app` が `install_authz` で組み込みます。

- Cookie（`__Host-paw_session`）の値を読み、**保存済みのデータだけ**から `Principal` を作ります（`users` の Role、受諾済みの `project_members` の Role）。Client が申告した Role・Header は読みません（Test 済み）。
- Cookie が無い、または Session ID の形（43 文字の URL-safe Base64）でなければ、**DB へ触れずに**匿名です。
- Session が有効でも、`users.status` が `active` でなければ匿名です（削除待ち・削除済みの User は即座に効かなくなる）。Role の変更も次の Request から効きます。
- DB が使えないときは 401 ではなく **503**（WebSocket は 1013）。Client が誤って Session が切れたと解釈しないためです。
- 同じ Request の複数の Guard は、Session を 1 回だけ引きます（Request に保存）。
- `DatabasePrincipalDirectory` は、Agent の操作のたびに User の現在の `Principal` を引き直す `PrincipalDirectory` です（`authz` の `authorize_agent_action`）。

### Session

- ID は 256 bit の乱数（`secrets`）。**DB には SHA-256 だけを保存**します（ID は Cookie にだけある）。
- Cookie: `__Host-paw_session`、`Secure`、`HttpOnly`、`SameSite=Strict`（設定で `Lax`）、`Path=/`、Domain なし。Remember Me のときだけ `Max-Age`（残りの寿命）。
- 寿命（既定）: **通常は 30 日間使わなければ失効し、開始から 90 日で必ず失効**。**Remember Me は最大 90 日**（使わなくても、使っても）。有効かどうかは、判定する文の中で **Database の時計**（`clock_timestamp()`）を読んで決めます。Test が差し込む時計は「Process の時計と Database の時計の新しいほう」として使うので、Process の時計が遅れていても寿命は長くなりません。
- 最終利用日時の更新は 60 秒に 1 回まで。**終わってから 30 日**たった行は、Login のたびに 50 行ずつ消します。終わった時刻は、無操作の期限（最後の利用 + 無操作の上限）と失効の時刻の早いほうで、Database の時計で判定します（無操作の期限は絶対の期限を超えず、CHECK 制約が保つので、絶対の期限だけを見ると 30 日で無操作になった通常 Session が 120 日目まで残ります）。
- **Rotation**: Login のたびに新しい ID を作り、Browser が持っていた古い Session は失効します（Session Fixation の防止）。Password の変更と Step-up では、同じ Session の ID を作り直し、古い ID は即座に効かなくなります。同時の Rotation は 1 つだけが成功します（Compare-and-Swap）。
- Role の変更では ID を作り直しません。ID は Role を持たず、Role は Request ごとに `users` から読むので、昇格・降格は次の Request から効きます。
- 端末の管理: 一覧、個別の Logout、他の全端末の Logout、Logout。失効の理由（`logout`、`revoked_by_user`、`logout_others`、`password_changed`、`password_reset`、`recovery`、`account_closed`、`admin`、`replaced`）は行に残ります。`AuthService.revoke_all_sessions_of` は、User を削除待ちにする処理が呼ぶための部品です（`users.status` が `active` でなくなれば Session は効かなくなりますが、復元されても生き返らないように行も終わらせます）。

### Login と Backoff

- **Argon2id**（`argon2-cffi`）。既定は 64 MiB、time 3、並列 4（RFC 9106 の 2 番目の推奨）。計算は専用の Thread（同時 2 件、待つ Job は最大 64）で行い、Event Loop を止めません。Login に成功したとき、Hash が現在の Parameter より弱ければ計算し直します（同時の変更を上書きしない）。
- **User の存在が分からない。** 誤った Password、存在しない名前、形が不正な名前、Login できない Account（`invited`、削除待ち、Password なし）は、同じ Error・同じ DB の処理回数・Password の検証 1 回（相手がなければ固定の Hash に対して検証）で失敗します（Test が DB の Transaction 数と検証の回数を比べます）。存在しない名前も、同じ Backoff で Lock されます（Account の Counter は Login name の Hash が鍵）。**時間は完全には揃えていません**（存在する Account の失敗は Audit を 1 行書く分だけ数 ms 長い。Argon2 は約数十 ms）。
- **Backoff**（`auth/throttle.py`）: Account は 5 回目の試行で Lock が始まる（1〜4 回は通常）。Lock は 30 秒、1 分、5 分、15 分、1 時間（最後を繰り返す）。接続元は 20 回目から同じ段階。24 時間試行がなければ忘れる。**永久 Lock はなく**（最大 1 時間）、Lock 中の試行は数えません。
  - 試行は Password を比べる**前**に、1 つの文で数えて予約します。Lock を作った試行は続きを判定し、Lock 中の試行は比べずに拒否します。**同時に大量の試行が来ても、比べられる Password は上限（5 つ）まで**です（別の接続で競わせる Test 済み）。
  - 成功すると Account の Counter は消え、接続元の Counter は自分の 1 回分だけ戻ります（その接続元の他の失敗は消えない）。
  - 接続元は `request.client.host`（IPv4 はそのまま、IPv6 は上位 64 bit）。Reverse Proxy 経由では Uvicorn が `X-Forwarded-For` から解決した Address なので、**信頼する Proxy の設定（`FORWARDED_ALLOW_IPS`）が前提**です。Proxy の設定が誤って全員が同じ Address に見えると、接続元の Lock が全員の Lock になります。
  - Password の変更と Step-up の Password の誤りも、同じ Account の Counter に数えます。
  - **Owner / Admin が解除**できます（`POST /users/{id}/unlock`。Admin は User だけ）。Owner が Lock された場合は、最大 1 時間待つか、`owner-recover` の Token を受け取れば Lock も消えます。
- **Rate Limit（Token の受け取り。Decision 0005 の条件）**: `POST /token/redeem` は、Token を読む前・Password の Hash を計算する前に、接続元ごと（5 回で Lock、60 秒から）と全体（30 回で Lock）を数えます。拒否された試行は Token の試行回数を使いません（Test 済み）。

### Password

- 最小 10 文字（要件）、文字種の強制なし、最大 256 文字（1,024 byte）。NFKC で正規化してから検査・Hash します。制御文字・Surrogate・未割り当ての Code Point は使えません。広く知られた Password（87 個の短い一覧）、3 種類以下の文字だけの Password、Login name と同じ、または 6 文字以上の Login name を含む Password、現在と同じ Password は拒否します（Code は `too_short`、`too_long`、`invalid_character`、`too_common`、`contains_login_name`、`same_as_current`）。
- **保存するのは Argon2id の Encoding だけ**です（`$argon2id$v=19$m=...`）。Password は Log・DB・Audit・Error のどこにも入りません（Test が全 Table の行と Log を検査します。SQLAlchemy の SQL 表示を運営者が有効にした場合、Hash の値が Parameter として表示されますが、Password と Session ID は表示されません）。
- **変更**は現在の Password を要求します。既定は他の端末の Session を維持（要件）、`revoke_other_sessions: true` で他の全端末を Logout します。この端末の Session ID は作り直します。
- **Reset・Recovery**（`AuthService` の Token を受け取る処理と、その共通の部品）は、全 Session を失効し、Password を置き換え、その Account の Login の Lock を消します。

### Owner の Token（Setup / Recovery）

`POST /api/v1/auth/token/redeem`（`{token, new_password}`）が `TokenRedeemer.redeem` を呼びます（[Owner の初期設定と復旧](#owner-の初期設定と復旧)）。

1. 上の Rate Limit を数える（超えれば 429。何も読まない）。
2. Password の Policy を検査し、Hash を計算する（Token を使う前。悪ければ Token は消費されない）。
3. `redeem` の `apply` が、**Token の消費と同じ Transaction で**、Password を設定し（既存の Hash は置き換わる）、**その User の全 Session を失効**し、Login の Lock を消し、`invited` の Owner を `active` にし、Credential 無効化の Hook（PAW-023 が Passkey の失効を足す）を実行し、Audit を書く。1 つでも失敗すれば全体を Rollback し、Token は消費されません。
4. 応答は `{purpose, passkey_required, next: "login"}`。**Session は作りません**（設定した後に通常の Login をします）。`passkey_required` は Owner の現在の Passkey Policy です。

`users.status` の更新に Web 用の Role へ UPDATE 権限を与えず、`SECURITY DEFINER` の関数 `paw_activate_invited_user`（EXECUTE のみ）を使います（下の「Database と権限」）。

### Passkey Policy（Owner が変える設定）と Step-up

- `auth_policy`（1 行、`version` つき）: Owner / Admin / User ごとの Passkey の要求（`required` / `optional`）、User へ Passkey を強く勧めるか、Step-up の有効時間（5〜240 分）。**既定は要件のまま**（Owner・Admin は required、User は optional で勧める、30 分）。Decision 0015 の 12 節（承認済み）が、要件の固定の方針を「Owner が変えられる設定の既定値」に読み替えます（Human の指示で、`REQUIREMENTS.md` の `[FIXED]`「Passkey Policy」の本文は変えず、その下に注記だけを追記しました。Human の回答 2026-09-25: Passkey の Step-up を必須にする。PAW-023 まで、この設定変更は本番では使えません。この制限は PAW-023 で解消しました）。
- **変更は Owner だけ**（`owner.auth_policy.manage`。Agent に委任できず、Audit は REQUIRED）。**Owner の Session の直近の Passkey の Step-up**（Policy の有効時間の内。Row Lock の下で Database の時計）が要ります。**Password の Step-up は数えません**（403 `step_up_method_insufficient`。Password を盗んだ者が `POST /step-up` で得られる Step-up を受け付けると、Owner / Admin の Passkey の要求を緩められてしまうため。要件: Owner / Admin の重要操作は Passkey の Step-up）。**そのため `PUT /policy` は、PAW-023 が入れた Passkey の Step-up（Passkey を設定した環境）で使えます**（Passkey が設定されていない間は既定値、つまり要件どおりの Policy が効きます）。PAW-022 の Test は Passkey の Step-up を Test の Fixture が Session の行へ書いて確かめ、PAW-023 の Test（`tests/test_passkey_http.py`）は実際の Passkey の Ceremony で端から端まで確かめます。Step-up の方法はその方法の Verifier だけが記録し、別の方法の鍵で登録した Verifier は拒否されます。`auth.step_up.satisfied` は「時間内に Step-up があった」だけを表すので、方法の強さは `method` で見ます。`expected_version` が現在と違えば 409 で、**同時の編集で更新が失われません**（別の接続で競わせる Test 済み）。同じ値の更新は Version を上げません。
- 変更は `auth_policy_changes`（誰が・いつ・各項目の変更前後。追記専用）と Audit（`auth.policy.update`）に、同じ Transaction で残ります。
- **効く範囲は新しい Sign-in と Session から**です。**既存の Session は失効も降格もしません**（厳しくしても黙って Logout されない。Test 済み）。`GET /session` の `auth.passkey` が、その人の要求（`requirement`）、登録の有無（`enrolled`。PAW-023 が `PasskeyRegistry` で答える）、`enrollment_required`（`required` で未登録）、`recommended`（User に勧める）を返します。
- **Passkey の強制は PAW-023 が実装しました**（[Passkey / Step-up](#passkey--step-up)）。`required` の Role は、Password で Sign-in すると制限された Session を得ます（Passkey がなければ登録だけ、あれば認証だけ）。Password の Login と `owner-recover` は常に使え、行き止まりはありません。`users.passkey_required` 列は Owner / Admin では CHECK 制約で `false` にできませんが、**Sign-in の処理はこの列を見ず `auth_policy` を見ます**（列と CHECK はそのままにする。Decision 0025 の 9 節）。
- **PAW-023 が差し込み口を埋めました**: (1) `AuthService(step_up_verifiers={AuthMethod.PASSKEY: PasskeyStepUpVerifier})`（Passkey を設定したときだけ。別の方法の鍵での登録は拒否される）。これで `PUT /policy` が端から端まで動きます。(2) `PasskeyEnrollment` は `PasskeyRegistry`（設定がなければ `NoPasskeys`）。(3) `credential_invalidators=(registry.revoke_all_in,)`（Token の受け取りと同じ Transaction で全 Passkey を失効する）。(4) Passkey は `password_credentials` ではなく別の Table `user_passkeys`。(5) 要求は `AuthPolicy.requirement_for(role)`。(6) `auth_sessions` に Gate の列を足した（0023）。
- **Step-up の差し込み口**: `StepUpVerifier`（`method`、`verify`）と `StepUpEvidence`。Password の実装（`PasswordStepUpVerifier`）が入っています。`POST /step-up` は成功すると Session に時刻と方法を記録して ID を作り直し、`auth.step_up`（方法、時刻、期限、`satisfied`）に出ます。Passkey の Verifier（`PasskeyStepUpVerifier`）は、Passkey を設定したとき `AuthService` に登録されます。Passkey の Step-up は専用の Ceremony（`/auth/passkeys/authenticate/*`）で記録します。

### CSRF

`SameSite=Strict` に加えて、`OriginCheckMiddleware`（`auth/csrf.py`）が、状態を変える Request（`POST`、`PUT`、`PATCH`、`DELETE`）の Origin を検査します。`Origin` があれば、**Request 自身の Origin（Scheme、Host、Port がすべて同じ。既定の Port を理解する。`https://h` は `https://h:443`）**か `PAW_ALLOWED_ORIGINS` のどれかであること（`null` は拒否）。**Authority だけの一致は認めません**（`https://h` への Request に `Origin: http://h` を付けて、HTTP の Page から POST する Login CSRF を防ぐため）。Request の Scheme は外部の Scheme（`scope["scheme"]`）で、Uvicorn が接続から、また `FORWARDED_ALLOW_IPS`（既定は Loopback）に載せた Proxy からの `X-Forwarded-Proto` から決めます（`server.py` が `proxy_headers=True` を明示しています。Login の接続元の Address と同じ信頼の設定です）。**Scheme が `http` でも `https` でもないとき（不明）は、`PAW_ALLOWED_ORIGINS` に載せた Origin（Scheme を含む完全な Origin）だけが一致します（既定は拒否）。** TLS を終端する Proxy の背後で、Proxy を `FORWARDED_ALLOW_IPS` に載せていないと、Browser の `https://…` の Origin は `http` の Request と一致せず拒否されるので、載せるか `PAW_ALLOWED_ORIGINS` に公開 Origin を書いてください。WebSocket の Handshake の Origin 検査（`require_allowed_origin`）は別で、Scheme を見ません（Session を使う Event を足す Issue で、この検査に合わせます）。`Origin` がなく `Sec-Fetch-Site` があれば `same-origin` か `none`。どちらもなければ Browser ではないとして通します（CLI、Script）。Login も対象です。拒否は 403 `forbidden_origin` で、Application は Request を見ません。`Host` の検証（`HostValidationMiddleware`）の内側で動きます。

### Audit

すべての認証の出来事を `audit_events` に**ID と列挙値だけ**で残します。Password、Hash、Session ID、Token、Login name は入りません。

| `action` | 内容 |
| --- | --- |
| `auth.login` | allow `authenticated` / deny `invalid_credentials`、`account_not_active`、`no_password`、`credentials_changed`（**存在する Account のときだけ**） |
| `auth.lockout` | deny `backoff_started`（Lock を始めた失敗 1 件につき 1 行） |
| `auth.unlock` | allow `unlocked` / deny `role_not_allowed`、`step_up_required`、`step_up_method_insufficient` |
| `auth.logout`、`auth.session.revoke`、`auth.session.revoke_others`、`auth.session.revoke_all` | Session の失効 |
| `auth.password.change`、`auth.password.set`（`setup`、`recovery`） | Password の変更・設定 |
| `auth.step_up` | allow `verified` / deny（Password の Step-up。Passkey は `auth.passkey.authenticate`） |
| `auth.policy.update` | allow `updated` / deny `role_not_allowed`、`step_up_required`、`step_up_method_insufficient`、`version_conflict` |
| `auth.passkey.*`（PAW-023） | 登録・認証・失効。[Passkey / Step-up](#passkey--step-up) |
| `auth.invitation.*`、`auth.pairing.*`、`auth.user.*`（PAW-024） | 招待、端末の Pairing、User の削除・復元。[User Invite / Device Pairing / Lifecycle](#user-invite--device-pairing--lifecycle) |

- Login の行は、Account の ID（`actor_id`、`actor_role`）と、接続元の Bucket を表す**不透明な UUID**（`resource_kind = login_source`。Bucket の Hash から作る仮名で、Address は保存しない）を持ちます。
- **存在しない名前の失敗は DB へ書きません**（Log に固定の 1 行。誰でも作れる行になり、Audit の Table は削除できないため）。Lock 中に拒否された試行も書きません。
- **変更と同じ Transaction で書きます**（Login、変更、失効、Token の設定、Policy の変更）。書けなければ変更も起きず、起きなかった変更の行も残りません。拒否は別の短い Transaction で Best Effort に書きます（書けなくても拒否のまま）。
- 各 Route の Guard（`require_capability`）の判定は、これとは別に `account.manage` などの Capability 名で 1 行残ります（`account.read` は拒否だけ）。認証されていない Request の拒否は DB へ書かず Log だけです（PAW-025）。
- **限界**: `AuditEvent` に「接続元」「名前の Hash」の項目がないため、存在しない名前の失敗の接続元は残りません。項目を足すには `audit_events` の Migration と Decision 0004 の変更が要ります（Decision 0015 で、足さないと決めました）。

### Database と権限

Migration `0022`（`down_revision` は `0087`。鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087 → 0022` です）は次の 5 つの Table を作り、Web の Role（`PAW_APP_DATABASE_ROLE`）に**各 Service が実際に使う最小の権限**だけを与えます（正確な一覧と Test は `tests/test_auth_grants.py`）。

| Table | 内容 | Web の Role の権限 |
| --- | --- | --- |
| `password_credentials` | User ごとの Argon2id の Encoding | SELECT、INSERT、`hash` と `changed_at` の UPDATE |
| `auth_sessions` | Session（ID の SHA-256、無操作・絶対の期限、Step-up、失効） | SELECT、INSERT、DELETE、寿命で変わる列の UPDATE（`user_id`、`created_at`、期限の上限は不可） |
| `auth_throttles` | Login の Backoff と Token の Rate Limit（`scope` と Hash した鍵ごと） | SELECT、INSERT、DELETE、Counter の列の UPDATE |
| `auth_policy` | 認証 Policy の 1 行（Trigger が Version を必ず 1 上げさせる） | SELECT と Policy の列の UPDATE（INSERT、DELETE なし） |
| `auth_policy_changes` | Policy の変更の履歴（追記専用） | SELECT、INSERT（Trigger が UPDATE、DELETE を拒否） |

- **`users` は変えていません**（Web の Role は SELECT と `updated_at` の UPDATE だけ）。Owner の Password を設定するとき `invited` → `active` にするために、`SECURITY DEFINER` の関数 `paw_activate_invited_user(user_id, now)`（`search_path` を固定し、`users` を Schema 名つきで参照する）を作り、Web の Role に **EXECUTE だけ**を与えます。`invited` の行を `active` にするだけで、削除済みの User の復活も、有効な User の削除もできません（Test 済み）。
- Web の Role は Token を作れず（Decision 0005 の条件 2）、Password の Table を書けます。**Application が侵害されれば Password を変えられる**点は Decision 0005 で受け入れ済みで、PAW-023 の Step-up が防ぐ手段です。
- 認証の処理は Pool を使わない専用の接続（`Database.run_abortable`）で、期限（`PAW_DATABASE_TIMEOUT_SECONDS`）で接続の Socket を閉じて止めます。DB が応答しなくても Login が固まらず、何も変更せずに 503 になります。Token を受け取る処理だけは、`TokenRedeemer` の既存の作り（Pool の Session）のままです。

### 同時実行

- Backoff の予約は 1 つの文（`INSERT ... ON CONFLICT DO UPDATE ... WHERE <Lock 中でない>`）で、別の接続から競わせても、比べられる Password は上限までです。
- `users` の行が Account の Credential の Lock です。Password の変更・Recovery は `FOR UPDATE`、Login は `FOR SHARE` を取り、Session を作る前に Credential が確認した値のままかを見直します。**古い Password を確認した Login が、Reset の後に Session を作ることはありません**（Test 済み）。
- 同じ Session の同時の Rotation・Step-up・Password の変更は 1 つだけが成功します。Policy の同時の変更も 1 つだけです。

### 制限と未確認の点

- **`PUT /api/v1/auth/policy`（Owner が変えられる Passkey Policy の変更）は、Passkey を設定した環境（`PAW_PASSKEY_RP_ID` と `PAW_PASSKEY_ORIGINS`）で使えます**。設定がなければ Passkey の Step-up を作れないので、Fail Closed のまま使えません（起動時に警告する）。Account の Lock の解除にも Passkey の Step-up を要求します（PAW-023）。Tool Broker の強い承認は別の `StepUpVerifier`（`tools/approvals.py`、Fail Closed）を持ち、`AuthServices.approval_step_up`（`PasskeyApprovalStepUp`）を渡した Deployment だけが Passkey の Step-up に結び付きます（User 単位の限界は [Passkey / Step-up](#passkey--step-up)）。
- Owner / Admin の Passkey が必須という要件は、PAW-023 が **Passkey を設定した環境で**強制します（制限された Session）。設定がなければ強制されず、Password だけで Login できます。
- Admin による強制 Reset の Token の発行、Owner / Admin の異常な失敗の信頼済み端末への警告は含みません（Decision 0015 の 14 節）。複数端末の追加（QR / Link の Pairing、Owner / Admin の既存端末での承認）は PAW-024 が実装しました（[User Invite / Device Pairing / Lifecycle](#user-invite--device-pairing--lifecycle)）。
- `/api/v1/events` の 2 つの Endpoint は、System Event しか流さない間は認証なしのままです（公開一覧に理由つきで載っています）。非公開の Event を足す Issue が `require_capability` を付けます。
- 存在しない名前と存在する名前の**時間は完全には揃っていません**（上記）。時間の差は Argon2 に比べて小さく、Rate Limit で回数が抑えられています。
- 認証の各呼び出しは新しい DB 接続を作ります（Pool を使わない）。Login 1 回で 2〜3 本、認証済みの Request ごとに 1 本です。負荷が高くなれば見直しが要ります。
- Session の ID の Rotation に猶予期間はありません（Password の変更の瞬間の別の Tab の Request は 401）。
- 失効・期限切れの Session と Backoff の行は、新しい Session・新しい鍵を作るたびに少量ずつ消します（別の Job はありません）。Login が長く無いと行が残りますが、Table は Session の数だけです。
- Cookie は常に `Secure` で、名前は `__Host-` つきです。開発で `http://localhost` を使う場合、Browser が `Secure` の Cookie を受け付けるか（Chrome と Firefox は `localhost` を安全な Context として扱う）は確かめていません。
- 実際の Browser、Reverse Proxy、TLS を通した動作は確かめていません（`TestClient` と実 PostgreSQL まで）。Cookie の属性は応答の `Set-Cookie` を検査しています。
- Web Client（UI）はありません（Login 画面、端末の一覧、Passkey の勧めの表示）。

### Test

`tests/test_auth_*.py`。Unit（`passwords`、`tokens`、`settings`、`argument_validation`、`csrf`、`provider`）、実 PostgreSQL の Service（`sessions`、`throttle`、`service_login`、`service_account`、`service_redeem`、`service_admin`。別の接続で競わせる Test を含む）、HTTP（`http`、`http_admin`。Cookie の属性、Role の一覧、CSRF、Rate Limit）、Migration（`migration`。Model との差分なし、上げ下げ、Trigger・関数）、Query Plan（`plans`。実際に送る文が Index を使えること。部分 Index を含む）、権限（`grants`。同じ Service の Test を非 Superuser の Web の Role で実行し、権限を列まで固定し、してはいけない操作を拒否）。時間は注入した時計で動かします（待たない）。

## Passkey / Step-up

[PAW-023](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/20) で実装しました（`paw_backend/auth/passkeys/`、`auth/stepup.py`、Migration `0023`、`api/v1/passkeys.py`）。
**Library の選定、Attestation・User Verification・Resident Key・署名 Counter の方針、「Passkey 必須」の強制の意味、重要操作の一覧、失効の規則、`users.passkey_required` 列の扱いは、[Decision 0025](../../docs/decisions/0025-passkey-webauthn-policy.md)（Approved。2026-09-26 に Human が承認）にまとめています。** 各点の判断と根拠、承認された内容は、Decision の本文と末尾の「承認時の決定」を参照してください。
Decision 0015 の 12・13 節と Issue #20 の追加条件（Owner が設定で変える Policy に従った強制、「必須で未登録」を行き止まりにしない、Passkey の `StepUpVerifier` の登録、他の重要操作と Tool Broker への結び付け、`users.passkey_required` 列の整理）を、すべてこの Issue で実装しています。

**実際の Browser と Authenticator では確かめていません。** Test は、W3C の仕様から書いた Software Authenticator（`tests/passkey_support.py`。`cryptography` で実際に署名し、CBOR と Authenticator Data を自前で組み立てる。検証する Library と Code を共有しない）が作る WebAuthn の Payload で、登録・認証の全体を通しています。

### 有効にする

Passkey は、次の 2 つの設定をしたときだけ有効です（両方か、どちらもなしか。片方だけは起動時に拒否）。

```text
PAW_PASSKEY_RP_ID=paw.example.org
PAW_PASSKEY_ORIGINS=https://paw.example.org
```

- `PAW_PASSKEY_RP_ID` は WebAuthn の Relying Party ID（公開 Host 名の Domain。IP は不可）。`PAW_PASSKEY_ORIGINS` は、Browser が Ceremony を実行してよい Origin の完全一致（Scheme・Host・Port。最大 8、`https`。`localhost` だけ `http` も可。Host は RP ID か、その Sub-domain）です。Browser が署名した `clientDataJSON` の Origin がこの一覧のどれかと**文字列として**一致しなければ拒否します。`PAW_ALLOWED_ORIGINS`（CSRF と WebSocket）とは別の設定です。
- **設定がなければ Passkey の機能は切れ、Passkey の要求は強制されません**（Passkey を登録できない環境で要求を強制すると、Owner が登録だけができる状態から出られず、行き止まりになるため）。起動時に警告を出し、`GET /auth/session` の `auth.passkey.available` が `false` になります。この間は、Passkey の Step-up が要る操作（Policy の変更、Account の Lock の解除、他の Account の Passkey の Reset）は使えません（Fail Closed）。
- `PAW_PASSKEY_RP_NAME`（既定 `Personal AI Workspace`）、`PAW_PASSKEY_CHALLENGE_TTL_SECONDS`（既定 300、30〜900）。

### Endpoint

`/api/v1/auth/passkeys` 以下（すべて `require_capability`。CSRF の Origin の検査と Body の 16 KiB の上限は他の認証 Route と同じ）。登録の Path が `enroll` なのは、`tests/test_owner_no_web_path.py` が「Owner の Setup・Recovery・登録の Route を持たない」ことを Path の語（`register` など）で確かめるためです（Python の Method 名は `register_begin` などで、WebAuthn の用語のまま）。`options` は `navigator.credentials.create()` / `get()` にそのまま渡せる JSON、Client の答えは `PublicKeyCredential.toJSON()` です。

| Endpoint | 認可 | 制限された Session | 内容 |
| --- | --- | --- | --- |
| `POST /enroll/begin` | `account.manage` | 可 | 登録の Options を返し、Challenge を保存する |
| `POST /enroll/finish` | `account.manage` | 可 | 答え（`credential`、任意の `name`）を検証して Passkey を登録する。Gate が開いたときは Session ID が変わり、新しい Cookie を設定する |
| `POST /authenticate/begin` | `account.manage` | 可 | 認証の Options（自分の有効な Passkey だけ）を返し、Challenge を保存する |
| `POST /authenticate/finish` | `account.manage` | 可 | 答えを検証する。**Passkey の Step-up として記録し、Session ID を作り直す**。制限された Session は Gate が開く |
| `GET /` | `account.read` | 可 | 自分の Passkey の一覧（ID、名前、作成・最終利用の日時、同期される Passkey か）。Credential の ID や公開鍵は返さない |
| `DELETE /{id}` | `account.manage` | 不可 | 自分の Passkey を失効する（Step-up が要る） |

| 状態 | Code |
| --- | --- |
| 制限された Session が、許されていない Route を呼んだ | 403 `passkey_required` |
| Step-up がない / Passkey の Step-up でない | 403 `step_up_required` / 403 `step_up_method_insufficient` |
| Challenge がない・期限切れ・使用済み | 400 `challenge_invalid`（Begin からやり直す） |
| 答えが検証に通らない（登録） | 400 `passkey_rejected`。認証の答えは、他の証明と同じ 403 `invalid_credentials` |
| 認証する Passkey がない | 409 `no_passkey` |
| その Credential は登録済み / 上限（10 個） / 必須の最後の Passkey | 409 `passkey_exists` / `passkey_limit` / `last_passkey` |
| 他人の・存在しない・失効済みの Passkey | 404 `not_found`（区別しない） |
| Passkey が設定されていない | 503 `passkey_unavailable` |
| 誤りが続く | 429 `rate_limited` と `Retry-After`（Password と同じ Backoff） |

形が正しくない答え（未知の Field、型違い、正準でない Base64url、大きすぎる値、Extension が多すぎるなど）は 422 です（値は返しません）。`POST /auth/step-up` は Password だけを受け付けます（`method: passkey` は 422）。

### 「Passkey 必須」を強制する: Session の Gate

Owner が設定する Policy（`auth_policy`）が `required` の Role（既定は Owner と Admin）は、**Password で Sign-in すると制限された Session** を得ます（`auth_sessions.passkey_gate`）。

| Gate | 条件 | Session ができること |
| --- | --- | --- |
| `open` | 要求が `optional`、Passkey が設定されていない、手順を終えた、または機能の前からある Session | 制限なし |
| `enrollment_required` | `required` で有効な Passkey が 0 | Passkey の**登録だけ**。行き止まりではない（Password の Login と `owner-recover` は常に使える） |
| `assertion_required` | `required` で Passkey が 1 つ以上 | Passkey の**認証だけ** |

- 制限された Session は、**すべての Route で既定で 403 `passkey_required`**（`SessionPrincipalProvider.get_principal`。WebSocket は 1008）。次の 7 つだけが通ります: `GET /auth/session`、`POST /auth/logout`、`GET /auth/passkeys`、`enroll/begin`・`enroll/finish`、`authenticate/begin`・`authenticate/finish`（`require_capability(..., allow_restricted=True)`。`tests/test_passkey_http.py` が、その一覧が正確にこれであることと、他の Route がすべて拒否することを固定します）。Agent が User の名前で行う操作は Session を持たないので、この Gate の対象ではありません。
- **Gate は Sign-in の Transaction の中で決めます**（Policy の要求と有効な Passkey の数を、User の行の `FOR SHARE` の下で読む。Passkey の登録と失効は `FOR UPDATE` で同じ行を Lock する）。`GET /auth/session` の `auth.passkey` が `gate`、`next`（`register` / `authenticate` / `null`）、`available` を返します。Sign-in の Audit の理由は、制限された Session のとき `authenticated_passkey_pending` / `authenticated_enrollment_only` です。
- **手順を終える**: 登録の Finish は Gate を開いて Session ID を作り直し、その Session を登録した Passkey に結び付けます。**登録は Step-up として記録しません**（Password だけで登録した Credential は、まだ何も証明していないため）。認証の Finish は Gate を開き、Session ID を作り直し、Passkey の Step-up を記録し、認証した Passkey に結び付けます。`assertion_required` の Session で、その間に Passkey がすべて失効した場合は、`enrollment_required` として扱います（登録を許す）。
- **既存の Session は影響を受けません**（Migration は既存の行を `open` にする。Owner が Policy を変えても、動いている Session は失効も降格もしない。0015）。
- **`users.passkey_required` 列（0021）は、強制に使いません**（Decision 0025 の 9 節。強制は `auth_policy` だけが決める。列と CHECK はそのまま）。

### Step-up と重要操作

Owner・Admin の重要操作は、Session に**Passkey の Step-up**（Policy の有効時間内。Password の Step-up は数えない）を要求します。判定は 1 か所（`auth/stepup.py`）で、Session の行を `FOR SHARE` で Lock してから Database の時計で `stepup_at + 有効時間 > now` を見ます（Lock の待ちで期限切れの Step-up が通らず、判定の後に Session が失効することもありません）。

| 操作 | 要求 |
| --- | --- |
| Policy の変更（`PUT /auth/policy`、Owner） | Passkey の Step-up（0015 で実装済み。**Passkey を設定した環境で端から端まで動く**。`tests/test_passkey_http.py` の Owner の一連の Test） |
| Account の Lock の解除（`POST /auth/users/{id}/unlock`、Admin・Owner） | Passkey の Step-up。対象を調べる前に判定する（Step-up のない Session に、Account の存在を教えない） |
| 他の Account の Passkey の Reset（`POST /auth/users/{id}/passkeys/reset`、Owner・Admin。#108） | 同上 |
| Passkey の追加 | すでに Passkey がある User: Passkey の Step-up（例外: 承認つきの Pairing の Session の最初の 1 つ。下記）。ない User: 直近の認証（Sign-in が有効時間内、または任意の Step-up） |
| Passkey の失効 | 要求が `required` の Role: Passkey の Step-up。それ以外: 任意の Step-up |
| Tool Broker の強い承認 | 下記 |

- 要求が `optional` に変えられた Role の重要操作にも、Passkey の Step-up を要求します（設定で変えられるのは「要求」と「有効時間」で、Step-up の要否ではない。Passkey を持たない Admin は Lock を解除できない）。
- **Tool Broker の強い承認**: `ApprovalService(step_up=services.approval_step_up)`（`PasskeyApprovalStepUp`）を渡すと、承認する User の**有効な Session のどれかに**、Policy の有効時間内の Passkey の Step-up があるときだけ `True` を返します（Password の Step-up、Gate が開いていない Session、`active` でない User は数えない。DB の失敗は例外で、`ApprovalService` が「Step-up なし」に倒す）。`ApprovalService` の既定は `FailClosedStepUp` のままで、Verifier を渡した Deployment だけが有効にします。**限界**: Step-up は User と時間に結び付き、承認そのもの・決める Session には結び付きません（`ApprovalService` が渡さないため）。承認の Endpoint（未実装）が入るときに、決める Session で Step-up する形にします。

### 登録と認証の Ceremony

- **Challenge**: 32 byte の乱数。`passkey_challenges` に **Session と用途（登録・認証）ごとに 1 行**（再度 Begin すると置き換わる）。**単回使用**（消費は `DELETE ... RETURNING`。答えが誤りでも消費する）、期限（既定 5 分）は**Database の時計で、行を Lock した後に**判定します。別の Session の答えは、Challenge を見つけられません（同じ User の別端末も）。
- **検証**（`ceremony.py`。WebAuthn の Library `webauthn` 3.0.1 を import する唯一の Module）: **User Verification は必須**、**Attestation は `none` だけ**（`none` 以外、`attStmt` の未知の Member、3 つ以外の Member は拒否）、Origin は設定との完全一致、RP ID Hash、`crossOrigin` と `topOrigin` の拒否、Algorithm は EdDSA・ES256・RS256、User Handle の一致。Library の例外の文（Client の Origin と Challenge を含む）は返しも Log もしません。
- **署名 Counter**: 保存した値より大きい、または両方が 0（Counter を持たない Authenticator）のとき受け付けます。判定と保存は 1 つの条件付き `UPDATE` で、同じ Assertion の同時の使用や再送が両方成功することはありません。満たさなければ拒否し（Audit は `sign_count_regression`、Log は固定の Warning）、**自動では失効しません**。
- **Credential の確認**: Step-up を記録する Transaction が、Credential が今も有効かを `FOR SHARE` で確かめます。検証している間に失効した Passkey は、Step-up を作れません。失効の UPDATE は、その Transaction を待ちます。
- **登録の上限は 1 User 10 個**。同じ Authenticator の Credential は `excludeCredentials` で重複させません。Credential の ID は全 User で一意です。
- **試行の制限**: 登録と認証の Finish の失敗は、Password の誤りと同じ Account と接続元の Backoff に数えます。

### 失効（Device の Revoke）

`DELETE /auth/passkeys/{id}` は 1 つの Transaction で、User の行を `FOR UPDATE` で Lock し、次を行います。

1. Passkey を失効する（行は残す。`revoked_reason = revoked_by_user`）。**要求が `required` の Role の最後の Passkey は失効できません**（409 `last_passkey`。全体を Rollback する）。
2. **その Passkey が開けた Session を終える**（`revoked_reason = passkey_revoked`。呼んだ Session 自身が該当すれば、その Session も終わり、応答は `signed_out: true` で Cookie を消す）。
3. **User のすべての Session の Passkey の Step-up を忘れる**（どの Credential でどの Step-up かは持たず、安全な側に倒す）。開いている Challenge も消す。
4. Audit（`auth.passkey.revoke`）を同じ Transaction で書く。

同時の失効（同じ Passkey、または 2 つの Passkey）は、User の行の Lock で 1 つずつになります（別の接続で競わせる Test 済み）。

**Lock の順序**: Passkey の行を、Session の行より先に Lock します（Step-up は Credential を `FOR SHARE` で確かめてから Session を更新し、失効と Recovery は Session の行に触れる前に Passkey の行を Lock する。Recovery は Passkey の失効を Session の失効より先に行う）。順序が逆だと、同じ Session の Step-up と失効が互いを待つ Deadlock になります（Lock を保持して競わせる Test が、逆にすると失敗することを確かめています）。

**Owner Recovery**（Decision 0005 の 7 節）: `AuthService(credential_invalidators=(registry.revoke_all_in,))` が、Token の消費と**同じ Transaction**で、全 Passkey を失効し（`revoked_reason = recovery`）、開いている Challenge を消します。どれか 1 つが失敗すれば全体を Rollback します。Recovery の後の Sign-in は `enrollment_required` の Session です。

### 他の Account の Passkey の Reset（#108）

Passkey の Device をすべて失った Admin（と User）の戻り道です（[Issue #108](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/108)。Decision 0025 の 7 節と「後続の Issue」、Decision 0015 の 14 節）。**方針の選択（誰が誰を Reset できるか、Password の扱い、Token の仕組みと有効期間）は [Decision 0032](../../docs/decisions/0032-passkey-owner-reset.md)（Approved、2026-09-28。Human が 5 点すべてを推奨どおりに承認）にまとめ、そのとおりに実装しています。**

`POST /api/v1/auth/users/{id}/passkeys/reset`（`admin.users.manage`。Agent に委任できない。制限された Session は 403 `passkey_required`）。

- **誰が誰を**: Owner は Admin と User を、Admin は User だけを Reset できます（Lock の解除と同じ規則）。**Owner は対象になりません**（Owner は `owner-recover`）。自分自身も対象になりません。それ以外は 403 `forbidden`、存在しない・`invited` / `active` でない Account は 404 `not_found`。
- **Step-up**: 操作する人の Session に、Policy の有効時間内の **Passkey の** Step-up が要ります（Password の Step-up は 403 `step_up_method_insufficient`、ない・期限切れは 403 `step_up_required`）。**対象を調べる前に判定します**（Step-up のない Session に、Account の存在を教えない）。
- **1 つの Transaction で**: 対象の `users` の行を `FOR UPDATE` で Lock し、(1) 全 Passkey を失効し（`revoked_reason = admin_reset`）、開いている Challenge を消し、(2) 全 Session を終え（`revoked_reason = admin`。Passkey の行を Session の行より先に Lock する。Decision 0025 の 15 節）、(3) **Password を消し**、未使用の Token を失効して、**1 回限りの Password 再設定 Token**（`purpose = password_reset`、既定 24 時間、`PAW_PASSWORD_RESET_TOKEN_TTL_SECONDS`）を発行し、(4) Audit（`auth.passkey.reset`）を書きます。どれかが失敗すれば全体を Rollback します。
- **応答**: `reset_token`（`pawst1.` で始まる Token。**この応答で 1 回だけ**返し、保存するのは Salt 付きの HMAC だけ。応答は `Cache-Control: no-store`）、`reset_token_expires_at`、`passkeys_revoked`、`sessions_ended`。操作した人は、この Token を別の経路で対象の人に渡します。**Owner / Admin は対象の Password を見ることも決めることもできません**（REQUIREMENTS.md）。
- **対象の人**: Web の `/setup`（Issue #262。「パスワードの再設定」）で、または直接 `POST /auth/token/redeem` に Token と新しい Password を渡します（Owner の Token と同じ Endpoint、同じ試行回数の上限と Rate Limit）。応答は `{"purpose": "password_reset", "passkey_required": ..., "next": "login"}`。新しい Password で Sign-in すると、要求が `required` の Role（既定は Admin）は `enrollment_required` の Session になり、Passkey を登録し直せます。Login の Lock も消えます。
- **Password を同時に消す理由**: Passkey だけを Reset すると、最初の 1 つの登録が Password の信頼に戻ります（Decision 0025 の 5 節の限界）。Password を盗んだ者が先に自分の Passkey を登録できないよう、古い Password はその時点で使えなくします。
- **Owner の Token を作れないこと**: Web の Role は、今も `setup_tokens` に INSERT できません（Decision 0005）。Token の行は `paw_issue_password_reset_token`（Migration `0108`、`SECURITY DEFINER`、`search_path` 固定）だけが作り、この関数は **Owner と、`invited` / `active` でない Account を拒否します**（何も変えずに `false` を返す）。有効期間は 72 時間まで（`created_at` から数えるので、`created_at` も Database の `clock_timestamp()` から前後 5 分以内でなければ拒否する。App と Database の時計が 5 分以上ずれていると Reset は拒否されます）。受け取る側（`TokenRedeemer`）も、Setup / Recovery の Token は Owner だけ、`password_reset` の Token は Admin と User だけに使わせます（役割は受け取るときに、User の行の Lock の下で見直す）。
- **同時の操作**: 対象の Sign-in（`FOR SHARE`）、登録（`FOR UPDATE`）とは User の行の Lock で、Step-up とは Passkey の行の Lock で順番になり、Reset の後に対象の有効な Session・Passkey は残りません（別の接続で競わせる Test、Lock を保持して待つ Test）。
- **Audit**: `auth.passkey.reset`（allow `reset` / deny `step_up_required`、`step_up_method_insufficient`、`role_not_allowed`、`not_found`。操作した人の ID と Role、対象の User の ID だけ）。Token の受け取りは `user.password_reset_token.redeem`（Owner の Token の `owner.token.redeem` と同じ理由の列挙値）、Password の設定は `auth.password.set` の `password_reset`（対象の人の ID と Role）。
- **限界**: Token を受け取った Owner / Admin は、その Token を自分で使って対象の Account を乗っ取れます（Audit の `auth.passkey.reset` と Token の受け取りの行が手掛かり）。Token の配送の経路（Mail など）はありません。

### Audit

| `action` | 内容 |
| --- | --- |
| `auth.passkey.register` | allow `registered`、`pairing_approved`（承認つきの Pairing の Session の、Step-up なしの最初の 1 つ。#154） / deny `challenge_invalid`、`verification_failed`、`already_registered`、`limit_reached`、`gate_not_allowed`、`step_up_required`、`step_up_method_insufficient` |
| `auth.passkey.authenticate` | allow `verified` / deny `challenge_invalid`、`unknown_credential`、`verification_failed`、`sign_count_regression`、`invalid_credentials` |
| `auth.passkey.revoke` | allow `revoked` / deny `step_up_required`、`step_up_method_insufficient`、`last_passkey`、`not_found`、`gate_not_allowed` |
| `auth.passkey.reset`（#108） | allow `reset` / deny `step_up_required`、`step_up_method_insufficient`、`role_not_allowed`、`not_found` |

Credential の ID、公開鍵、Challenge、名前、Origin は入りません（ID と列挙値だけ）。変更は同じ Transaction、拒否は別の短い Transaction で Best Effort に書きます。制限された Session の 403 は書きません（Sign-in の行に理由が残る）。

### Database と権限

Migration `0023`（`down_revision` は `0088`。鎖は `... → 0087 → 0022 → 0083 → 0043 → 0030 → 0027 → 0071 → 0086 → 0088 → 0023`）は、`user_passkeys`（Credential の ID、公開鍵、署名 Counter、名前、Authenticator の種類、Backup の状態、作成・最終利用・失効の日時と理由）と `passkey_challenges` を作り、`auth_sessions` に `passkey_gate`（既存の行は `open`）と `passkey_id`（Session を開けた Passkey）を足し、`revoked_reason` に `passkey_revoked` を加えます。

Web の Role（`PAW_APP_DATABASE_ROLE`）の権限は、実際に実行する文だけです（`tests/test_passkey_grants.py`）。

| Table | 権限 |
| --- | --- |
| `user_passkeys` | SELECT、INSERT、`sign_count`・`last_used_at`・`backed_up`・`revoked_at`・`revoked_reason` の UPDATE。DELETE なし。`credential_id`・`public_key`・`user_id` は変えられない |
| `passkey_challenges` | SELECT、INSERT、DELETE、`challenge`・`created_at`・`expires_at` の UPDATE |
| `auth_sessions`（追加分） | `passkey_gate`・`passkey_id` の UPDATE。`auth_method` は変えられない |

**守れないもの（Decision 0005 が Password で受け入れたものと同じ）**: Web の Role は Passkey の行と Gate を書けなければならないので、**Application が侵害されれば、自分の Passkey を登録し、Gate を開けられます**。

`downgrade()` は 2 つの Table と 2 つの列を破棄します（**登録された Passkey がすべて失われる**。開発・Test 用）。`passkey_revoked` の Session は `admin` に付け替えます。

Migration `0108`（#108。`down_revision` は `0034`。鎖は `... → 0088 → 0023 → 0041 → 0034 → 0108`）は、`user_passkeys.revoked_reason` に `admin_reset`、`setup_tokens.purpose` に `password_reset` を加え、`paw_issue_password_reset_token`（`SECURITY DEFINER`。EXECUTE は Web の Role だけ、PUBLIC からは取り消す）を作ります。Table の権限は変えません（Web の Role は `setup_tokens` に INSERT できず、`password_credentials` を DELETE できないまま。`tests/test_passkey_reset_grants.py`）。`downgrade()` は関数を消し、**`password_reset` の Token を削除し**（受け取る前なら、その User は Password も Token もない状態になる）、`admin_reset` の Passkey を `recovery` に付け替えます。

### 制限と未確認の点

- **実際の Browser、Authenticator（Touch ID、Windows Hello、Security Key）、Reverse Proxy、TLS を通した動作は確かめていません**（Software Authenticator と `TestClient`、実 PostgreSQL まで）。Counter・Flag・Attestation の匿名化・`transports` の実機の癖は未確認です。
- 固定した Library（`webauthn` 3.0.1、`cryptography` 50.0.1）は、最新であることと、公開された脆弱性がないことを 2026-09-26 に PyPI と GitHub で確かめましたが、3.0.1 は固定の前日の公開です（Decision 0025）。
- **Passkey を設定しなければ、要求は強制されません**（上）。
- Owner が最初の Passkey を登録する前は、Password を盗んだ者が先に自分の Passkey を登録できます（最初の 1 つは Password の信頼に依存する）。
- Admin が全 Passkey を失ったときは、Owner が Reset します（#108、上）。Owner は `owner-recover` で戻れます。
- Attestation を検証しないので、同期される Passkey（`backup_eligible`）も使えます（記録はしている）。
- Tool Broker の Step-up は User 単位です（上）。
- Passkey だけの Sign-in、Passkey の名前の変更は含みません（複数端末の追加は PAW-024 の Pairing）。
- Commit が期限で中断された場合、登録や Step-up が反映されたかは分かりません（一覧で確かめる。Session ID を作り直す応答が届かなければ、Sign-in し直す）。

### Test

`tests/test_passkey_*.py`。Unit（`settings`、`types`、`ceremony`、`argument_validation`。全 Method × 引数 × 不正な値、DB に届かないことを確認）、実 PostgreSQL の Service（`registration`、`authenticate`、`gate`、`revoke`、`sensitive`。別の接続で競わせる Test、Lock を保持して待つことを確かめる Test を含む）、HTTP（`http`。Owner の一連の流れ、制限された Session の Route の一覧、Error の形、Cookie の配信、CSRF、Body の上限）、Migration（`migration`。Model との差分なし、上げ下げ、全制約の境界）、Query Plan（`plans`）、権限（`grants`。同じ Service と HTTP の Test を非 Superuser の Web の Role で実行し、権限を列まで固定し、してはいけない操作を拒否）。時間は注入した時計で動かします（待たない）。Software Authenticator は `tests/passkey_support.py` です。他の Account の Reset（#108）は `tests/test_passkey_reset*.py`（Service、HTTP、Migration、非 Superuser の Web の Role での権限）です。

## User Invite / Device Pairing / Lifecycle

[PAW-024](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/21) で実装しました（`paw_backend/auth/onboarding/`、Migration `0124`、`api/v1/accounts.py`）。**Backend（API・Service・DB）だけで、Web の画面（招待の受け取り、QR の表示・読み取り、承認の画面）はありません。**
Issue #21 には Goal の本文がないため、要件（`REQUIREMENTS.md` の「User Invitation / Multi-device Login」「User Lifecycle」「User Deletion Retention」）が決めていない値と選択（招待 Token の有効期限、Pairing の状態遷移と承認の流れ、「本人確認」の意味、User の状態遷移と削除・復元の権限、この Issue に含めないこと）は、**[Decision 0033](../../docs/decisions/0033-user-invitation-and-device-pairing.md)（Approved。2026-09-28 に Human が承認）** にまとめました。判断点 12 以外は推奨どおりに承認され、判断点 12 は **Owner / Admin の承認に確認 Code を要る**に変わりました（下記）。数値は設定か定数です。

### Endpoint

`/api/v1/auth` 以下（CSRF の Origin の検査と Body の 16 KiB の上限は他の認証 Route と同じ）。

| Endpoint | 認可 | 内容 |
| --- | --- | --- |
| `POST /invitations` | `admin.users.manage` + Passkey の Step-up | User を招待する（`invited` の行と、1 度だけ返す招待 Token。Admin は `user`、Owner は `user` / `admin`） |
| `POST /invitations/{user_id}/reissue` | 同上 | 未使用の Token を失効して、新しい Token を返す |
| `POST /invitations/{user_id}/revoke` | 同上 | 未使用の Token を失効する（User は `invited` のまま） |
| `POST /invitations/redeem` | **公開** | 招待 Token と新しい Password で Account を `active` にする。**Session は作らない**（`{next: "login"}`） |
| `DELETE /users/{user_id}` | `admin.users.manage` + Passkey の Step-up | `active` → `pending_deletion`（全 Session と Pairing の失効）、`invited` → `deleted`（招待の取消） |
| `POST /users/{user_id}/restore` | `owner.user_restore`（Owner だけ）+ Passkey の Step-up | `pending_deletion` → `active`（削除から 30 日以内） |
| `POST /pairing` | `account.manage`（信頼済み端末） | 新規端末の追加: 1 回限りの Pairing Token（`link_path` は `/pair#<Token>`）。同じ User の生きている Pairing は失効する |
| `DELETE /pairing` | `account.manage` | 同じ User の生きている Pairing をすべて失効する |
| `GET /pairing/pending` | `account.read` | 承認を待つ新しい端末（端末名、提出の時刻、期限） |
| `POST /pairing/{pairing_id}/approve` | `account.manage` + Passkey の Step-up | 承認を待つ端末を承認する。Body は `{"confirmation_code": "…"}`（新しい端末に表示された確認 Code。必須） |
| `POST /pairing/{pairing_id}/reject` | `account.manage` | 承認を待つ端末を拒否する |
| `POST /pairing/claim` | **公開** | 新しい端末が Token（と必須の端末名、`remember_me`）を出す。一般 User は `200 completed`（Cookie を設定）、Owner / Admin は `202 pending_approval` と 1 回限りの `claim`、確認 Code `confirmation_code`（どちらもこの応答で 1 度だけ） |
| `POST /pairing/complete` | **公開** | 新しい端末が `claim` を出す。承認済みなら `200 completed`（Cookie）、承認待ちなら `202 pending_approval` |

| 状態 | Code |
| --- | --- |
| Token / Claim が受け付けられない（誤り・未知・期限切れ・使用済み・失効・拒否・試行上限、すべて同じ応答） | 400 `invalid_token` |
| Login name が使用済み | 409 `login_name_taken` |
| 状態が合わない（`active` の User の招待の再発行、削除待ちの User の削除など） | 409 `invalid_state` |
| Active / Archived の Project の唯一の受諾済み Manager | 409 `ownership_transfer_required` |
| 復元の 30 日を過ぎた | 409 `retention_expired` |
| Role の規則（Admin が Admin を招待・削除、自分自身の削除など） | 403 `forbidden` |
| Step-up がない / Passkey の Step-up でない | 403 `step_up_required` / 403 `step_up_method_insufficient` |
| 確認 Code がない・違う（承認の時。回数を数える） | 403 `confirmation_code_mismatch`（Body がなければ 422） |
| 対象がない（存在しない User、Owner、他人の Pairing、確認 Code の試行を使い切った Pairing） | 404 `not_found` |
| 公開 Route の Rate Limit | 429 `rate_limited` と `Retry-After` |

### 招待（invite-only registration）

- **Self registration の経路はありません。** User の行を作れるのは招待だけで、公開の Route は Token を使う `POST /invitations/redeem` だけです（`tests/test_authz_routes.py` の公開一覧に理由つき）。
- Web の Role は `users` に INSERT できないので（0021・0022 の方針）、招待は `SECURITY DEFINER` の関数 `paw_invite_user`（`user` / `admin` の `invited` の行だけ。Owner は作らない）を使います。Web の Role の権限は EXECUTE だけです。
- 招待 Token は `pawiv1.<ID>.<Secret>`（Owner の Token と同じ作り: Secret は 256 bit、DB には Salt つき HMAC-SHA256 だけ、Audit と Log では `audit_ref` で呼ぶ）。**有効期間は既定 72 時間**（`PAW_INVITATION_TTL_SECONDS`、600 秒〜14 日。DB の CHECK も 14 日まで）、**試行の上限は `PAW_SETUP_TOKEN_MAX_ATTEMPTS`**（既定 5。使い切った Token は二度と使えない）、1 User に未使用の Token は 1 つまで（Partial Unique Index）。
- 受け取りは、Owner の Token と同じ接続元ごと・全体の Rate Limit（`redeem_source` / `redeem_global`）を Token を読む前に数え、Password の Policy を検査して Hash を計算してから、1 つの Transaction で User の行 → Token の行の順に Lock し、試行を数え、Token が正しく User がまだ `invited` なら、Password を設定し、Token を使用済みにし、`paw_change_user_status` で `active` にし、Audit を書きます。拒否された Token の試行は Commit します（Rollback しない）。Login name を含む Password だけは Token を読んだ後に分かるので、その場合は全体を Rollback し、Token は消費されません。

### Pairing（QR / リンク）

```text
issued ──(一般 User の新端末が Token を出す)──────────────→ completed（新しい Session）
issued ──(Owner / Admin の新端末)──→ claimed ──(承認)──→ approved ──(新端末が Claim を出す)──→ completed
                                     claimed ──(拒否)──→ rejected
issued / claimed / approved ──(本人の失効・新しい発行・User の削除)──→ revoked
```

- **信頼済み端末**は、Passkey の Gate が開いた有効な Session です（制限された Session は発行も承認もできない）。
- Pairing Token（`pawpr1.…`）の有効期間は **10 分**（要件の初期値。`PAW_PAIRING_TOKEN_TTL_SECONDS`、60〜3600 秒）。**1 User に生きている Pairing は 1 つまで**で、新しい発行は旧 Token を先に失効します（Partial Unique Index も同じ）。Token は URL の Fragment（`/pair#<Token>`）に置くので、Server の Access Log や `Referer` に残りません。QR は Client が「公開 Origin + `link_path`」を符号化します。
- 新しい端末の提出は、接続元ごと・全体の Rate Limit（新しい `pairing_source` / `pairing_global`。値は `redeem_*` の設定。**正しい Token・Claim は数えた回数を戻す**ので、承認待ちの Polling で Lock されない）と、Token ごとの試行の上限（`PAW_SETUP_TOKEN_MAX_ATTEMPTS`。**Token が `issued` の間だけ数える**。使用済みの Token への誤った提出は数えないので、QR を見た第三者が承認待ちの行を Lock できない）を数えます。**同じ Token の同時の提出は片方だけが成功**します（別の接続で競わせる Test 済み）。
- **一般 User** は Token の所持だけで新しい Session を得ます（Decision 0033 の判断点 5）。**Owner / Admin**（提出の時点の Role で判定）は Token を使用済みにして、1 回限りの Claim（`pawpc1.…`。**検索の鍵は Pairing の ID ではなく、新しい乱数の `claim_id`**。QR に載る Pairing の ID を知っていても Claim を当てられず、Claim の試行の回数も使えない）を受け取り、**Claim の時点から 10 分以内**に同じ User の信頼済み端末が承認するのを待ちます。**承認には、承認する Session の直近の Passkey の Step-up が要ります**（拒否には要らない）。Passkey が設定されていない環境では Owner / Admin は Pairing で端末を追加できず、Password の通常の Login が残ります。
- **確認 Code**（Decision 0033 の判断点 12。Human が 2026-09-28 に確認 Code を要ると決定）: Owner / Admin の新しい端末は、Claim と一緒に短い確認 Code（8 文字。`23456789ABCDEFGHJKMNPQRSTVWXYZ` の 30 文字。約 39 bit）を 1 度だけ受け取り、画面に表示します。承認する人は、**新しい端末に表示された Code を信頼済み端末で入力**します（`approve` の `confirmation_code`。大文字・小文字、空白、`-` は区別しない）。Code がない・違うと承認は拒否されます。
  - **生成**: Claim の時に OS の CSPRNG（`secrets`）で作ります。Pairing Token とも Claim とも独立なので、Token から推測できません。**Claim ごとの Code** で、別の Claim（置き換えられた前の Pairing、他の User の Pairing）の Code は通りません。
  - **保存と比較**: DB には Code ごとの乱数の Salt と `HMAC-SHA256(Salt, Code)`（`confirm_salt` / `confirm_hash`）だけを置き、`hmac.compare_digest` で比べます。形式が不正な入力も同じ量の計算をします。
  - **試行の上限**: 違う Code・Code なしは `confirm_attempts` を 1 増やし（Step-up の確認の**後**。Step-up のない Session は Code を試せない）、Audit（deny `confirmation_code_mismatch`）と同じ Transaction で Commit します。**3 回目で Pairing を終わらせます**（`revoked`、`ended_reason = confirmation_failed`、Audit は deny `confirmation_attempts_exhausted`）。同時の承認も Pairing の行の Lock で直列になり、回数は漏れません（別の接続で競わせる Test 済み）。
  - **期限**: Code は Claim と同じ行にあり、Claim の期限（10 分）が過ぎれば承認できません。
  - **表示しない場所**: 承認待ちの一覧（`GET /pairing/pending`）には Code を出しません。承認する人に「両方の画面を見比べて押す」だけをさせず、自分の新しい端末から読んで入力させるためです。Log、Audit、例外の Message、`repr` のどれにも Code は入りません（Test で確かめる）。
  - **防ぐもの**: QR を盗み見た第三者が正しい端末より先に Token を出すと、承認待ちは第三者の 1 件になり、正しい端末の提出は拒否されます。承認する人の端末には Code が表示されていないので、承認は通らず、3 回で Pairing は終わります（判断点 12 の乗っ取り。Test 済み）。
  - **一般 User の Pairing** は承認がないので確認 Code もありません（判断点 5 は推奨どおり Token の所持だけ）。
- 新しい Session は `auth_method = pairing`（`auth_sessions` の CHECK に追加。Step-up の方法ではない）で、Step-up を持ちません。Passkey の Gate は、一般 User は Password の Sign-in と同じ規則、承認された Owner / Admin は `open`（承認した端末の Passkey の Step-up が、新しい端末での Passkey の認証の代わり）です。Passkey の登録は既存の `/auth/passkeys/enroll/*` で、既に Passkey を持つ User は Passkey の Step-up が要ります（Decision 0025）。
- **承認つきの Pairing の Session の Passkey の登録（Issue #154、Decision 0043 の判断点 11 の案 A、承認済み）**: 端末に固定された Passkey しか持たない Owner / Admin が、新しい端末で 2 つ目の Passkey を登録できるように、次をすべて満たす Session は、**その Session での最初の 1 つの登録に限って** Passkey の Step-up なしで登録できます。
  - Session の `auth_method = pairing` で、それを作った `device_pairings` の行（`created_session`）が `completed` かつ `approval_required`（信頼済み端末の Passkey の Step-up と確認 Code を経た承認）。一般 User の Pairing（承認なし）、Password の Sign-in の Session、承認した側の Session は対象外です。
  - Session の作成（Pairing の完了）から Policy の `stepup_window_minutes`（既定 30 分）以内。
  - その Session がまだ Passkey を登録していない（`device_pairings.passkey_allowance_ended_at` が NULL）。Session の登録は、Step-up の有無によらず（同期される Passkey で Step-up して登録した場合も）この列を埋めます。User の Passkey の失効も、全 Session の Passkey の Step-up を消すのと同じ Transaction で、その User の未使用の分を終わらせます（Step-up の代わりなので、Step-up より長く残さない）。
  - 判定は Begin と、Credential を保存する Transaction（User の行の `FOR UPDATE` の下）の両方で行い、保存の Transaction が `passkey_allowance_ended_at IS NULL` の条件つきで列を埋めます（同時の 2 つの登録でも 1 つだけ通る）。Challenge は従来どおり単回使用です。
  - 登録は Step-up として記録しません（Decision 0025）。Session に Passkey の Step-up は付かず、Passkey の Step-up が要る操作は、新しい Passkey での認証の後に行います。Audit は `auth.passkey.register` の allow `pairing_approved`（通常の登録は `registered`）です。
  - Migration `0154`: `device_pairings.passkey_allowance_ended_at`（`timestamptz`、NULL 可）と CHECK `ck_device_pairings_allowance_needs_approval`（`completed` かつ `approval_required` の行だけが持てる）、Web の Role にその列の UPDATE。
- **他の Account の Passkey の Reset（#108）** も、同じ Transaction で対象の生きている Pairing を失効します（`ended_reason = credentials_reset`、Audit は `auth.pairing.revoke` の allow `reset`）。Reset の前に発行した Pairing Token や承認済みの Claim で、Reset の後に Session を得られないようにするためです。
- Lock の順序は、どの操作も User の行（`FOR UPDATE`。削除・復元は `FOR NO KEY UPDATE`）→ Pairing の行です。

### User の状態遷移（Lifecycle）

| 遷移 | 操作 |
| --- | --- |
| （なし）→ `invited` | 招待 |
| `invited` → `active` | 招待 Token の受け取り |
| `invited` → `deleted` | 招待の取消（`DELETE /users/{id}`。消す個人データがないので直ちに `deleted`） |
| `active` → `pending_deletion` | 削除（同じ Route） |
| `pending_deletion` → `active` | 復元（Owner だけ、30 日 = 720 時間以内。Database の時計で判定） |
| `pending_deletion` → `deleted` | 30 日後の定期の消去（`user-erasure-run`。Table の Owner が個人データを消して検証してから記録する。下の「削除の後続（Issue #127）」） |

- `users.status` を変えるのは `SECURITY DEFINER` の関数 `paw_change_user_status(user_id, from, to, now, actor)` だけで、上の 4 つの遷移だけを許し、**Owner の行は変えません**。Web の Role に `users.status` の UPDATE 権限はありません。関数は同じ文で `user_status_changes`（追記専用。Trigger が UPDATE・DELETE を拒否し、Web の Role は SELECT だけ）に履歴を 1 行書きます。30 日の起点はこの履歴です。`user_status_changes.user_id` の外部キーは **RESTRICT** で、履歴を持つ User（招待で作った User は全員）の `users` の行は物理削除できず、Tombstone として残ります（後続の消去の設計の制約。Decision 0033 の判断点 11）。
- 削除は、User の行の Lock（`FOR NO KEY UPDATE`。Project の Service が Member の行を足すときの外部キーの `KEY SHARE` と衝突しない）と、その User が Manager である Project の行の Lock（`FOR UPDATE`、ID の順。Project の Service が Member の変更ごとに取る Lock）の下で、状態の変更、**全 Session の失効**（`account_closed`）、生きている Pairing の失効、Audit を 1 つの Transaction で行います。Active / Archived の Project の**唯一の生きた Manager**（受諾済みで、本人の Account が `active`。削除待ちの共同 Manager は数えない）は削除できません（`ownership_transfer_required`）。同時の 2 人の Manager の削除、Manager の退出・降格との競合は、Project の行の Lock で直列になります。
- Admin は User を、Owner は User と Admin を削除できます。Owner と自分自身は対象になりません。削除・招待の取消・復元はすべて Passkey の Step-up が要ります。
- 削除の Transaction は、その User の開始済みの Passkey の Ceremony（`passkey_challenges`）も消します。実行中の Task の安全停止と 30 日後の消去は、下の「削除の後続（Issue #127）」です。

### Audit

| `action` | 内容 |
| --- | --- |
| `auth.invitation.issue` | allow `issued` / `reissued`、deny `role_not_allowed`・`step_up_required`・`step_up_method_insufficient`・`login_name_taken`・`invalid_state` |
| `auth.invitation.revoke` | allow `revoked` / `superseded` / `cancelled` |
| `auth.invitation.redeem` | allow `redeemed`、deny `token_mismatch`・`token_expired`・`token_used`・`token_revoked`・`attempts_exhausted`・`user_not_eligible` |
| `auth.pairing.issue`、`auth.pairing.revoke`（`revoked`・`superseded`・`account_closed`・`reset`） | 発行と失効（確認 Code の試行を使い切った終了は `auth.pairing.approve` の deny `confirmation_attempts_exhausted` で残る） |
| `auth.pairing.claim` | allow `pending_approval`、deny（Token の理由） |
| `auth.pairing.approve`、`auth.pairing.reject` | allow `approved` / `rejected`、deny `step_up_required`・`confirmation_code_mismatch`・`confirmation_attempts_exhausted` など |
| `auth.pairing.complete` | allow `completed`（`resource_id` は新しい Session。新規端末の登録）、deny（Claim の理由） |
| `auth.user.delete` | allow `deletion_pending` / `invitation_cancelled`、deny `role_not_allowed`・`step_up_required`・`ownership_transfer_required`・`invalid_state` |
| `auth.user.restore` | allow `restored`、deny `role_not_allowed`・`retention_expired`・`invalid_state`・`step_up_required` |
| `auth.user.task_stop`（Issue #127） | allow `user_deletion`（削除中の User の Task を Cancel した。`resource_kind` は `task`、Project つき、Actor なし） |
| `auth.user.erase`（Issue #127） | allow `erased` / `checkouts_released` / `data_erased` / `copies_confirmed`、deny `tasks_active`・`checkouts_remaining`・`copies_pending`・`verification_failed`・`erasure_failed`（`resource_kind` は `user`、Actor なし） |

ID と列挙値だけです（Token、Token ID、Claim、確認 Code、Login name、端末名は入りません。Token は `audit_ref`、Pairing は `audit_ref` を `pairing_id` として外に見せます）。変更は同じ Transaction、拒否は別の短い Transaction で Best Effort に書きます。**未知の Token ID と形式不正の Token、Lock 後の試行は DB に書かず**、Log に固定の 1 行だけです（誰でも作れる行になるため。Owner の Token と同じ方針）。

### Database と権限

Migration `0124`（Revision ID は Issue の番号で、Decision 0024 と紛れないよう 124 と書く）の `down_revision` は `0108` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087 → 0022 → 0083 → 0043 → 0030 → 0027 → 0071 → 0086 → 0088 → 0023 → 0041 → 0034 → 0108 → 0124`。統合時に並びを確認します）。

| Table | Web の Role の権限 |
| --- | --- |
| `user_invitations` | SELECT、INSERT、`attempts`・`used_at`・`revoked_at`・`revoked_reason`・`locked_at` の UPDATE（Hash・Salt・User・期限は変えられない） |
| `device_pairings` | SELECT、INSERT、Pairing の寿命で変わる列の UPDATE（Claim と確認 Code の Salt・Hash・試行の回数を含む。`user_id`、Token の Salt・Hash、`created_at`、`issued_by_session` は不可）。DELETE なし |
| `user_status_changes` | SELECT だけ（書くのは 2 つの関数） |
| 関数 `paw_invite_user`、`paw_change_user_status` | EXECUTE だけ（`PUBLIC` からは外す） |

`auth_sessions.auth_method` の CHECK に `pairing`、`auth_throttles.scope` の CHECK に `pairing_source`・`pairing_global` を足します。正確な権限と、してはいけない操作の拒否は `tests/test_onboarding_grants.py` が固定します（同じ Service と HTTP の Test を非 Superuser の Web の Role で実行します）。**守れないもの**: Web の Role は招待・Pairing の Token を INSERT し、Password と Session を書くので、Application が侵害されれば招待された Admin の作成や他人の Session の作成ができます（0005・0022・0025 が受け入れた種類の限界）。`downgrade()` は 3 つの Table と 2 つの関数を破棄し、Pairing で作った Session と Pairing の Throttle の行を消します（開発・Test 用）。

### 制限と未確認の点

- Decision 0033 は **Approved**（2026-09-28）です。判断点 12 だけが推奨から変わり、確認 Code を実装しました。確認 Code を新しい端末だけに表示して承認側で入力する形、長さ（8 文字）、試行の上限（3 回）は、2026-09-28 に Human が確認しました（定数。`paw_backend/auth/onboarding/pairing.py`）。
- 実際の Browser・QR の読み取り・Reverse Proxy を通した動作は確かめていません（`TestClient` と実 PostgreSQL まで）。
- 一般 User の Pairing は Token の所持だけで Session ができます（QR の盗み見・リンクの転送。10 分以内）。Pairing の完了は Audit に残り、端末の一覧から個別に Logout できます。
- 招待の取消・削除の後も `users.login_name` は一意のまま予約され、同じ Login name で招待し直せません（Decision 0033 の判断点 10）。
- 30 日後の消去・実行中の Task の停止は Issue #127 で実装しました（下記。[Decision 0043](../../docs/decisions/0043-user-deletion-follow-ups.md) は **Approved**）。User の一覧の Endpoint、Web の画面は後続の Issue です。
- 公開 Route の時間は揃えていません（存在する Token の失敗は Audit の INSERT が加わる）。

### 削除の後続（Issue #127）

[Issue #127](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/127)（Decision 0033 の判断点 9 と 6 の後続）。選択は **[Decision 0043](../../docs/decisions/0043-user-deletion-follow-ups.md)（Approved）** にまとめました。判断点 6（Pairing した新しい端末での Passkey の追加）は Decision で提案しただけで、**承認まで実装しません**。

- **実行中の Task の停止**（`paw_backend/orchestrator/user_sweep.py`）: Backend の中の定期の Loop（`PAW_USER_TASK_STOP_INTERVAL_SECONDS`、既定 60 秒、0 で止める、10〜3600）が、`pending_deletion`（と `deleted`）の User が作った Active な Task と、その Task の Active な Queue Entry を探し、PAW-032 の **Cancel**（`Actor.policy()`、理由 `User deletion started`）とその Entry の Cancel を 1 つの Transaction で行います。その Transaction は User の行を `FOR SHARE` で Lock するので、復元（`FOR NO KEY UPDATE`）と直列になり、復元の後の Task は止めません。状態から探すので（Outbox の Table はない）、削除と競って後から現れた Task も次の周期で止まります。共有 Project の中の、その User の Task も止めます。1 つ止めるたびに `auth.user.task_stop` を Best Effort で書きます。形は Project の削除の停止（`ProjectTaskStopper` / `ProjectTaskStopLoop`）と同じです。
- **新しい実行・外部の認証**: 削除の Transaction がすでに全 Session を失効し、`SessionPrincipalProvider` は `active` でない User を匿名にし、`DatabasePrincipalDirectory`（Agent の委任）は `active` 以外を解決しません。GitHub（`gh auth`）・SSH の鍵は DB になく、各 User の Linux Account の中にあります。Backend がその Account として `git` / `gh` を動かす経路（`LoginNameAccountDirectory`）は `active` の User だけを引くので、削除の時点で使えなくなります。鍵そのものの失効（`authorized_keys` の行の削除、`gh auth logout`）は配備側の作業で、この Backend は User の HOME に触れません（Decision 0043 の 4）。
  - **鍵の失効は必須の作業として追跡します**（Codex P1、PR #142）。削除の Transaction が `auth.user.credentials` / deny `credentials_pending`（Actor つき）を書き、`user-erasure-run` は**削除の初日から**（30 日を待たずに）毎回、確認のない `pending_deletion` の User ごとに deny `credentials_pending` を書いて `ACTION REQUIRED: user <id> (credentials_pending)` を出し、終了コード 3 で終わります（`OnFailure=` の通知で Owner に届く）。運用者は、その User の `gh auth logout`（GitHub の Token の失効）、`authorized_keys` の Backend の鍵の行と `/etc/paw/ssh-keys/<user>.key` の削除（または Linux Account の Lock）を行ってから `user-erasure-run --credentials-revoked <user id>` を実行します（User の行を Lock して allow `credentials_revoked`、Actor なし）。確認は、その削除の開始より後のものだけが数えます（復元して再び削除すれば、もう一度要ります）。`--copies-erased` で `deleted` になった User は対象から外れます。一覧にない ID（知らない ID、確認済み、復元・消去された User）を `--credentials-revoked` に渡すと、何も記録せずに ID ごとに `NOTHING TO CONFIRM: user <id>` を出します（終了コードは変えません）。Timer は 1 日 1 回なので、削除の直後に手で実行してください。
- **30 日後の消去**（`paw_backend/auth/onboarding/erasure.py`、`python -m paw_backend.cli user-erasure-run`）: systemd の Timer（[`deploy/systemd/paw-user-erasure.*`](deploy/systemd/)、`OnCalendar=daily`）が 1 日 1 回、Table の Owner（`PAW_MIGRATION_DATABASE_URL`）で動かします。対象は `pending_deletion` になってから 720 時間以上経った User（復元が `retention_expired` で拒否されるのとちょうど同じ User。Owner は対象外）です。User ごとに 1 つの Transaction で、User の行を Lock し（`lock_timeout` 5 秒）、次を行います。
  - Active な Task / Queue Entry が残っていれば拒否（`tasks_active`）。管理下の Checkout（`repository_checkouts`。User の Linux Account の中の Clone）が残っていれば拒否（`checkouts_remaining`）。運用者が Directory を消してから `--checkouts-removed <user id>` を付けて実行すると、その行を消して（`checkouts_released`）続けます。
  - 個人データを消す: Password の Hash、Passkey とその Challenge、Session、Pairing、招待、Setup / Reset の Token（認証情報）、本人の Conversation（Message、Session State、Journal も。これを出典にした Memory の Source は `source_deleted_at` を付けて参照が外れる）、`user` Scope の Memory の Version と Version が残らない Memory、Consolidation の Key、本人が提案して承認されなかった Shared Memory の候補（`shared_memory_candidates` の `pending`・`rejected`。候補は出典の Memory の本文の複製を持つ）（Private Memory）、`connection_quotas`（個人設定）、Project の Membership。
  - 同じ Transaction で、それらの Table にその User の行が 0 行であることを数え直します（違えば全体を戻す、`verification_failed`）。運用者が DB の外の複製（DB の Backup / WAL、User の Linux Account の中の Files と GitHub / SSH の認証情報、Recovery の複製）を消して `--copies-erased <user id>` を付けて実行したときだけ、同じ Transaction で `users.status` を `deleted` にして `user_status_changes` に 1 行（`changed_by` は NULL）、`auth.user.erase` / `copies_confirmed` と `erased` を書きます。確認がなければ DB の中の消去は Commit し（`data_erased`）、User は `pending_deletion` のまま（deny `copies_pending`、終了コード 3）です（要件の「消去と検証が終わるまで `Deleted` と表示しない」。Decision 0043 の 6）。確認は、**前の実行が DB の中の消去を Commit した後の実行でだけ**受け付けます（`data_erased` の Audit が既にあり、その実行が 1 行も変えないとき）。消す Transaction の間に取った Backup / WAL は消す行を持つためです。最初の実行に `--copies-erased` を付けても `copies_pending` で終わるので、運用者はその時点までの Backup / WAL を消してから、次の実行で確認します。
  - 残すもの: `users` の行（ID、Login name、Role、時刻。最小限の削除記録で、Login name は予約のまま）、状態の履歴、`audit_events`、Project に属するもの（Task の入力とその Log・Event、Research Scratch と Claim、本人以外にも見える Memory の Version。Private から Project へ広げた Memory は、広げた Version が同じ本文を持ったまま残る。Connection の使用量、Tool の承認とその要約）、承認済みの Shared Memory の候補（本文は既に Shared Memory）。User を指す列を持つ Table ごとの扱い（消す・ID だけ残す・本文ごと残す）は Decision 0043 の D 節の表にあります。
  - 拒否・失敗は `auth.user.erase` の deny を別の短い Transaction で書き、User は `pending_deletion`（Access なし）のまま、Command は終了コード 3 で終わり、`OnFailure=` の Unit が Owner に知らせます。翌日の実行で再試行します。成功した User は `deleted` なので再実行しても何も変わりません。2 つの実行は Advisory Lock で直列になります（2 つ目は終了コード 1）。
  - Web の Role はこれを実行できません（多くの Table に DELETE がなく、`paw_change_user_status` は `pending_deletion` → `deleted` を許さない。`tests/test_onboarding_grants.py`）。Migration は増やしていません。
  - DB の Backup / WAL、Recovery Projection・Recovery Git の履歴、Linux Account の中の Files は Job が消さず、確かめられないので、運用者の `--copies-erased` の確認があるまで `deleted` にしません。それらを入れる機能は、自分の消去の手順を足す必要があります（Decision 0043 の 6）。Memory Markdown Projection（PAW-045）の `users/<user-id>/` は、消去の後の次の `memory-projection-run` が DB と突き合わせて消します（消去の Job は確かめないので、その Directory の Backup と合わせて `--copies-erased` で確認します）。

```sh
cp apps/backend/deploy/systemd/paw-user-erasure*.{service,timer} /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now paw-user-erasure.timer
```

### Test

`tests/test_onboarding_*.py`。Unit（`units`。Token の形式、状態遷移の表、Role の規則、設定）、実 PostgreSQL の Service（`invitations`、`pairing`、`lifecycle`。別の接続で競わせる Test を含む）、HTTP（`http`）、Migration（`migration`。Model との差分なし、上げ下げ、関数の許す遷移と Owner の保護、履歴の追記専用、外部キーの Index）、権限（`grants`。同じ Service と HTTP の Test を非 Superuser の Web の Role で実行し、権限を列まで固定する）。時間は注入した時計で動かします（待たない）。Issue #127 は `tests/test_orchestrator_user_sweep.py`（Task の停止。`grants` でも Web の Role で実行）、`tests/test_orchestrator_user_sweep_app.py`（Loop の起動と設定）、`tests/test_user_erasure.py`（消去、拒否、巻き戻し、Lock）、`tests/test_user_erasure_cli.py`（Command、systemd の Unit）です。

## Tool Broker / Capability Policy

[PAW-031](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/27) で実装しました（`paw_backend/tools/`、Migration `0031`）。
Migration `0031` の `down_revision` は `0033` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031`）。Application Role への権限は、共通の `grant_app_privileges`（PAW-025）で付与します。
設計は [Tool 権限](../../docs/SECURITY_TOOL_PERMISSIONS.md) と [要件](../../REQUIREMENTS.md) の「Tool Broker / Capability Policy / Secret Isolation」「Tool approval boundary」に従います。
**HTTP の Endpoint はありません**（承認の Endpoint は認証済みの Session が必要なため PAW-022 以降）。`create_app` にも組み込んでいません。呼び出すのは後続の Orchestrator（PAW-034）と API です。
Tool の実装、Sandbox、Task Budget（PAW-033）、Step-up 認証（PAW-023。Passkey の Step-up の Verifier は `paw_backend.auth.passkeys.approvals.PasskeyApprovalStepUp`）は含まず、それぞれ差し込み口（Protocol）だけを持ちます。

Agent の Tool 呼び出しは `ToolBroker.request(call)` を通り、`ALLOW` / `NEEDS_APPROVAL` / `DENY` と固定の理由コードを返します。
**Broker は何も実行しません。** 許可された呼び出しの実行は、注入する `ToolExecutor` を呼ぶ `ToolRunner.run` だけが行います（Broker に実行の入口はありません）。
Broker は [認可（PAW-025）](#認可rbac--capabilityと-audit) の判定に**上乗せして狭めるだけ**で、置き換えも拡張もしません。Approval で委任不可の操作が許可されることもありません。

```python
broker = ToolBroker(
    registry,
    authorizer,
    PostgresApprovalStore(database),
    audit_sink,
    budget=budget_provider,
    task_activity=PostgresTaskActivity(database),
)  # 既定は Budget 不明・Task 不明 = 拒否
tasks = TaskService(database, listeners=[approval_service.revoke_on_task_end])
runner = ToolRunner(broker, executor)  # executor: ToolExecutor
outcome = await runner.run(
    ToolCall(name, arguments, task_context)
)  # 毎回、新しく判定する
```

`ToolCall` の `tool` と `arguments` だけが Model の出力です。Task、委任元 User、`AgentGrant`、Task Scope、Task の **Run**（`TaskRun(attempt, retry_count)`。Worker が開始された Task の `attempt` と `retry_count`）は Backend が `TaskContext` に解決します。`run` は必須で、Task Lifecycle の `paw_backend.tasks.TaskRun`（`TaskEvent.run` / `TaskSnapshot.run`）をそのまま渡します（Broker に別の `TaskRun` はなく、似た別のクラスは `TypeError` です。別クラスだと Run が等しくならず、現在の Run が `task_superseded` になってしまうため）。

### Capability と Approval level

Tool は自分の Capability class を `ToolSpec` で宣言します（Backend のコードだけが宣言し、生成後は変更できません）。
Level は `ToolPolicy` が「Capability class × Environment × Scope の状態」から決め、Tool の Level は class ごとの Level のうち**最も厳しいもの**です（`ToolSpec.min_level` は引き上げだけができ、下げられません）。
表にない組み合わせは `DENY` です（既定拒否）。`DEFAULT_TOOL_POLICY` の 36 マスは `tests/test_tools_policy.py` が 1 マスずつ文字列で固定しています。

| Capability | 範囲内（Project-local） | 範囲外の Host | 範囲外（Path / Project / Credential） | Host 全体の環境（範囲内） |
| --- | --- | --- | --- | --- |
| `read` | `AUTO` | `APPROVAL`（正確な URL を見て決める） | `DENY` | `AUTO` |
| `write` | `SCOPED_AUTO` | `APPROVAL`（Task Scope を超える外部 write） | `DENY` | `APPROVAL` |
| `execute` | `SCOPED_AUTO` | `DENY` | `DENY` | `APPROVAL` |
| `network` | `SCOPED_AUTO` | `APPROVAL` | `DENY` | `APPROVAL` |
| `credential-use` | `SCOPED_AUTO` | `DENY` | `DENY` | `STRONG_APPROVAL` |
| `destructive` | `APPROVAL` | `DENY` | `DENY` | `STRONG_APPROVAL` |

この表は 36 マスのうち 24 マスです（Project-local の 3 列と、Host 全体の環境の「範囲内」）。残りの 12 マス（Host 全体の環境の「範囲外の Host」と「範囲外」）は、Project-local の同じ列と同じ値です（「範囲外の Host」は `read` / `write` / `network` が `APPROVAL`、`execute` / `credential-use` / `destructive` が `DENY`。「範囲外」は全て `DENY`）。
「範囲外の Host」は、対象のうち Host だけが `TaskScope.hosts` の外にある場合です。Path・Project・Repository・Credential のどれかも外にあれば「範囲外」になり、こちらが優先します。

- 例: `web.fetch`（read + network）も Issue 作成（write + network）も、Task の Host の外なら `APPROVAL`。`git.merge` は `min_level=STRONG_APPROVAL` で `STRONG_APPROVAL`。Credential を使う呼び出しは、Host が Task の Host でも、その Credential の使える Host でなければ `DENY`（下の Credential）。
- **Task Scope の範囲外は Policy で許可できません。** `ToolPolicy` は、範囲外（`out_of_scope`）を `DENY` 以外にする表を作れません（`ValueError`）。Host だけは、Task の Host を超える読み取り・外部 write を `APPROVAL` にします（要件の「通常 Task scope を超える外部 write」）。
- Host 全体の環境（package、service、firewall、proxy、mount）を変える Tool は `environment=Environment.HOST` を宣言します。宣言は Tool 側で、呼び出しでは選べません。この環境では読み取り以外は `APPROVAL` 以上です。
- **Credential plaintext の取得は常に `DENY` です**（下の Credential）。

**要件との違い。** 表は次のように解釈しています。要件の表と同じにはなっていない点（**厳しい方向と、Tool 側の宣言に頼る方向の両方**）を隠さず書きます。この表と解釈は [Decision 0006](../../docs/decisions/0006-tool-broker-policy.md)（Approved。2026-09-25 に Human が承認）に記録しています。

- 厳しい方向:
  build / test / lint などの実行は `SCOPED_AUTO`（実行は Project のコードを走らせ、書き込みもできるため。人の確認が要らない点は `AUTO` と同じ）。
  Task Scope 内の一時ファイルの削除も `destructive` なので `APPROVAL`（`SCOPED_AUTO` にするには「一時ファイルだけを消す」Tool を別に宣言する必要があり、まだ決めていない）。
  Task の Host の外への Web の読み取りは、要件の「Web / Docs の read-only 取得: `AUTO`」と違い `APPROVAL`（Host の指定がなければ、どの Host へも行ける）。
- **緩い方向（Tool 側の宣言が前提）:**
  Task Scope 内の `credential-use`（handle を使う）は `SCOPED_AUTO` です。要件の `STRONG_APPROVAL` の項は Credential の**登録・更新・削除**で、使用は分類されていません（AI 専用 Branch への push と PR 作成は `SCOPED_AUTO`）。Credential を管理する Tool は `min_level=STRONG_APPROVAL` を宣言してください（Agent には委任できない操作です）。
  Host 全体の `sudo` / 特権操作は、要件では `STRONG_APPROVAL` ですが、表は `HOST` 環境の `write` / `execute` を `APPROVAL` にしています。特権の Tool は `min_level=STRONG_APPROVAL` を宣言する必要があります（表は Tool の中身を知りません）。
  Human はこの 2 点を、条件つきで承認しました（Decision 0006）。**Tool の登録時のレビューで、Credential を管理する Tool と特権 Tool が `STRONG_APPROVAL` を宣言していることを確認してください。**

### 判定の順序

前の段階が通った場合だけ次へ進み、各段階は**狭める方向にしか**働きません。

1. 呼び出しの形。`ToolCall` でなければ `invalid_call`。Tool 名は登録済みの名前と**完全一致**だけ（大文字小文字、空白、Zero-width、Unicode の見た目が近い文字は別の名前）。なければ `unknown_tool`。
2. `returns_credential_plaintext` の Tool は `credential_plaintext_denied`。引数を Tool の宣言（`ArgumentSpec`）と照合します。宣言にない引数、足りない必須の引数、型の違い（`"true"` は bool でなく、`True` は int でない）、長さや範囲の超過は `invalid_arguments`。Path / Host / URL / Project / Repository / Credential handle は正規化して `invalid_target` または下の理由で拒否します。文字列に Credential の平文があれば `credential_plaintext_in_arguments`。
   **長さの検査は Credential の走査より先**です（Tool の宣言した `max_length`、Path / URL / Host / handle は種別ごとの上限）。1 回の呼び出しの文字列の合計にも上限（262,144 文字）があり、超えたものは走査も正規化もしません。
3. 対象を Task Scope と比べ（Symlink を解決）、Level を決めます。`DENY` なら `path_out_of_scope` / `host_out_of_scope` / `project_out_of_scope` / `repository_out_of_scope` / `credential_out_of_scope` / `remote_not_in_repository`（下の「Repository の ACL」）/ `policy_denied`。
4. 認可（PAW-025 の `authorize_agent_action`）。委任元 User の権限と `AgentGrant` の積集合で、拒否は `authz_denied`（`authz_reason` に PAW-025 の理由）。Authorizer が失敗または想定外の答えなら `authz_unavailable`。
   **Repository の呼び出しは、Repository とその ACL で判定します**（下の「Repository の ACL」）。Project の Resource だけでは Repo ACL の override（読み取り専用、Agent 禁止）が効かないためです。
5. Task Budget（`BudgetProvider`）。超過は `budget_exceeded`、不明は `budget_unknown`、Provider の失敗・Timeout・想定外の答えは `budget_unavailable`。
5a. **Worker の Queue の Lease（全ての呼び出し。Issue #126、[Decision 0046](../../docs/decisions/0046-tool-call-lease-fencing.md)）**。`TaskContext.lease`（Queue の Entry、Worker の ID、Claim の世代 `claim_count`: Fencing Token）が、いま Task の Entry の有効な Lease であることを `LeaseVerifier.check(task_id, lease)` に尋ねます（本番は `QueueLeaseVerifier` → `TaskQueue.holds_lease`。Database の時計で判定する読み取りで、Lock も延長もしません）。失った・期限切れ・別の Claim に引き継がれた Lease は `lease_lost`、答えが得られない（Verifier がない、失敗、Timeout、想定外の答え）は `lease_unavailable`（Fail closed）。単独で拒否できる他の検査の**後**（受け渡しに最も近い位置）で、Working Set の Repository の利用の Admission（`admit_repository_use`: 予約と変更の記録。Issue #85）と Approval を開く・使う処理の**前**に行うので、Lease を失った Worker は呼び出しを実行せず、人に承認を求めることもしません。
6. `AUTO` / `SCOPED_AUTO` は `ALLOW`（`auto` / `scoped_auto`）。`APPROVAL` / `STRONG_APPROVAL` は、**Task が Worker の Run でまだ動けること**（`TaskActivityProvider`。完了・失敗・取り消し済み、不明、読めない、Retry / Restart で別の Run に替わった、は `task_not_active` / `task_unknown` / `task_state_unavailable` / `task_superseded`）を確認してから、下の Approval に進みます（承認者に見せられない呼び出し、Open な承認が多すぎる、直前に却下された、は `approval_not_displayable` / `approval_limit_reached` / `approval_cooldown`）。

判定は `AuditSink` へ記録します（下の Audit）。**記録できない `ALLOW` は `DENY`（`audit_unavailable`）になります。**
Approval の要求（`NEEDS_APPROVAL`）を作る前に、Path・認可・Budget の判定が済んでいるため、実行できない呼び出しの承認要求は作りません。

### Tool Registry

`ToolRegistry` は起動時に一度だけ `ToolSpec` の一覧から作り、追加・置換・削除の方法がありません。`ToolSpec` は Tool 名、Capability class、対応する PAW-025 の Capability（必須）、引数の宣言、Environment、`min_level`、`requires_budget`（既定 `True`）を持ちます。
宣言の整合性は生成時に検査します。**Host / URL の引数を持つ Tool は `network`、Credential handle の引数を持つ Tool は `credential-use` でなければならず**、Project-local の `write` / `destructive` は触る対象（Path / Host / URL / Project の**必須**の引数）を宣言しなければなりません
（対象のない書き込みは、常に「範囲内」に見えるため。省略できる引数は対象を宣言したことになりません）。`network` は必須の Host / URL、`credential-use` は必須の handle が要ります。Repository への書き込み（PAW-025 の `project.repo.write` / `project.pr.create`）の Tool は、触れる Repository を表す**必須の Path か Repository の引数**が要ります（Host / Project は Repository を表さず、URL は Backend が登録した Remote の下にあるときだけ表すため、これらだけでは Repository の ACL を効かせられません）。Tool 名は `unknown` と `approval*` を使えません（Audit の action と衝突するため）。

### Task Scope と正規化の契約

`TaskScope` は、Task が触れる Path の Root（先頭が相対 Path の基準）、Host、Project（Project の状態つき）、使える Credential handle、作業対象の Repository（`repositories`、下の「Repository の ACL」）を持ちます。比較は**正規化した形どうしの完全一致**で、Prefix や Wildcard の一致はありません（`scope.py` の docstring が契約の正本です）。

- **Path**: 絶対 Path、または先頭の Root からの相対。`.` と空の Segment は取り除き、**`..`（と `...`、空白や点だけの Segment）は畳み込まず拒否**します（Symlink の先の `..` は File System と字句上で食い違うため）。
  `\`、`~` で始まる名前、`%2e` `%2f` `%5c`、制御・書式・Separator 文字、NFKC で変わる文字（全角の `．．／`、合字、分解形）、1024 文字超は拒否。
  範囲内の判定は `path == root or path.startswith(root + "/")`（`/srv/w/task-evil` は `/srv/w/task` の外）。**大文字小文字は区別します**（大文字小文字を区別しない File System では誤拒否になるだけで、逸脱にはなりません）。
- **Symlink**: `PathResolver`（既定は `os.path.realpath` を別 Thread で）で Path と Root を解決し、解決後の Path が解決後の Root の中にあることを確認します。解決が失敗・Timeout・不正な答えなら `path_resolution_unavailable`。
  **これは呼び出しの前の確認です。** 確認の後に File System が変わる（TOCTOU）ため、Executor は Root の外へ Symlink をたどらずに開く必要があります（`openat2` の `RESOLVE_BENEATH` など）。
- **Host / URL**: ASCII のみ（国際化 Domain は `xn--`）、小文字化、末尾の `.` を 1 つ除去、Label を検査。数字で終わる Host は厳密な Dotted-quad の IPv4 だけ（`127.1`、`0x7f.1`、`2130706433` は拒否）。
  URL は `http` / `https` の既定 Port だけで、ユーザー情報（`user@`）、`\`、空白は拒否します。Scope の Host と**完全に一致**したときだけ範囲内です（`github.com.evil.com` も `gist.github.com` も外）。
- **Project** は正規形の UUID、**Credential handle** は `cred_` + 32 桁の 16 進だけ。
- **Repository** は正規形の UUID（`ArgumentKind.REPOSITORY`）で、Task の作業対象（`TaskScope.repositories`）にあるものだけです（なければ `repository_out_of_scope`）。

### Repository の ACL

Project の Member でも、Repository ごとの ACL override（`read` / `write` / `agent`。要件の「Project / Repo Permission Inheritance」）で、読み取り専用や Agent の操作禁止にできます。
Broker は、呼び出しがどの Repository に触れるかを **Backend が作った `TaskScope.repositories`**（`ScopedRepository`: Repository の ID、Project、Worktree の Path、**解決済みの `RepoAcl`**、**Repository を表す URL の `remotes`**）から決め、その Repository に対する `Resource.repository(...)` で `authorize_agent_action` を呼びます。ACL を読むのは Authorizer（PAW-025 の `decide` / `decide_agent`）で、Broker は判定を自分で作りません。

| 触れる Repository | 決まり方 |
| --- | --- |
| 呼び出しが名指し | `repository` 引数（`ArgumentKind.REPOSITORY`）。Task の作業対象にない ID は `repository_out_of_scope`（DENY） |
| Path | **Symlink を解決した後の** Path が、Repository の Worktree（同じく解決する）の中にあるもの。入れ子の Repository の中の Path は、外側と内側の**両方**に触れます（厳しい方の ACL が効く） |
| URL | Backend が Repository に登録した **Remote（`ScopedRepository.remotes`）の下にある** URL は、その Repository に触れます（`.../repo` の下は `.../repo/info/refs` まで。`.../repo-evil`、`.../repo.git`、大文字小文字違いは下ではありません。`..`・`\`・`;`・`%2e` `%2f` `%5c` を含む Path は Remote の外へ出られるため下と見なしません。Query は Path ではないので無視）。`repository` 引数を持つ Tool の URL が**別の** Repository の Remote の下なら、その Repository の ACL も効きます（片方が読み取り専用なら `authz_denied`） |
| Host | **Repository を表しません**（同じ Host に多くの Repository があるため） |

- **Repository に触れる呼び出しの URL は、作業対象のどの Repository の Remote の下にもなければ拒否します**（`remote_not_in_repository`、Level は `DENY`）。同じ Host の Repository は数多くあり、`repository` 引数だけを認可すると、Executor が受け取る URL（Model が書いたもの）が ACL を解決していない別の Repository を指せてしまうためです（例: 書き込める B を名指しし、`remote` に読み取り専用の A の URL）。
  Remote を登録しない Repository は URL を持たず、URL を伴う呼び出しは通りません（既定は拒否）。Remote は、Executor に渡す綴り（`.../repo` と `.../repo.git`、API の Base URL）ごとに登録します（1 つの Repository に 8 つまで。Query・末尾の `/`・Host だけの URL・`..` などは登録時に `ValueError`）。
  Host の規則が先です（Scope の外の Host は従来どおり上の表で決まります。Credential を使わない書き込み（`write` + `network`）も読み取りも `APPROVAL`、Credential を使う・`execute` / `destructive` を持つ Tool は `DENY`）。Repository に触れない呼び出し（`web.fetch` など）の URL は、これまでどおり Host の検査だけです。
- **ACL が不明なら拒否します。** `ScopedRepository.acl=None`（Backend が解決できなかった）は `inherit` とは読まれず、`authz_denied`（`authz_reason=repo_acl_unresolved`）。ACL は Repository と Project が一致するものだけを `ScopedRepository` に入れられます（違えば構築時に `ValueError`）。
- **ACL は呼び出しごとの現在の値です。** Task の Scope は呼び出しごとに作り直すため、ACL の変更は次の呼び出しから効きます。承認を使うときも認可をもう一度行うので、ACL が狭まった後は承認済みの呼び出しも `authz_denied` になり、承認は消費されません。
- **Repository への書き込み**（PAW-025 の `project.repo.write` / `project.pr.create`）の Tool は、触れる Repository を **Path か Repository の必須引数**で宣言しなければなりません（`ToolSpec` の生成時に `ValueError`）。それでも作業対象のどの Repository にも触れない呼び出し（作業対象の外の Path など）は `repository_not_identified` で拒否します（ACL を読めない書き込みは通しません）。
- 読み取りと Agent 実行（`project.read`、`project.task.run` など）で、触れる Repository がない呼び出しは、これまでどおり Project の Resource で判定します。引数のない Tool は Repository の ACL では判定できないことを、既知の制限に書きます。
- Repository を表さない Project の Capability（`project.chat`、`project.settings.manage` など）は Project の Resource のままです（PAW-025 は、これらに Repository の Resource を渡すと拒否します）。
- 判断の理由と、Human が承認した点（2026-09-25）は [Decision 0006](../../docs/decisions/0006-tool-broker-policy.md) の「8. Repository の ACL」。

### Working Set の役割の Ceiling

Issue #85（[Decision 0030](../../docs/decisions/0030-task-working-set-model.md) の 4 節、#85 の制約 2）。Repository の ACL（上）とは別の軸で、呼び出しが触れる Repository ごとに、Task の Working Set での役割（`ScopedRepository.role`）が上限を掛けます。**両方が許すときだけ**許可し（AND）、**Approval があっても超えられません**（Approval を開く前に拒否します）。役割を上げるには Working Set の Tool を通します。

| 役割 | `project.repo.write` | `project.pr.create` | `execute` の Tool |
| --- | --- | --- | --- |
| `referenced` | 拒否 | 拒否 | 拒否 |
| `working` | 可 | 拒否 | 可 |
| `target` | 可 | 可 | 可 |

- 判定は `authorize_agent_action` の前（Level の表の `DENY` の後）です。役割が解決できない Repository（`role=None`: Working Set にない、壊れた項目）に触れる呼び出しは、読み取りも含めて `repository_role_unresolved` です（`referenced` とは読みません）。上限を超える呼び出しは `repository_role_insufficient`。
- **書き込みの Capability の一致**: `write` / `destructive` を持ち、Repository に触れる呼び出し（Path、`repository` 引数、Remote の下の URL のどれでも）の `authz_capability` は `project.repo.write` か `project.pr.create` でなければなりません（`repository_write_capability_mismatch`。`project.task.run` などで Ceiling の外から書き換える経路を塞ぐ）。登録時にも、`project_local` で `write` / `destructive` を持ち Path か Repository の引数を持つ Tool は、この 2 つ以外の Capability では `ToolSpec` が `ValueError` です（URL だけで Repository を指す Tool は登録では見えないため、呼び出し時の検査が要ります）。
- **`execute` の Tool**（Test、Build、任意の Command。#85 の制約 2）は、`authz_capability` に関係なく、触れる Repository が `working` か `target` のときだけ通します。Repository に触れない実行（Task の Root の、どの Repository の外か）は従来どおりです。
- **保存された役割での再判定と変更の記録**: 上の判定は呼び出し側の `TaskContext.scope` の役割で行うので、Scope を作った後に降格・削除があると古い役割で通ってしまいます。そこで Broker は、Repository に触れる呼び出しを許可する前に（Approval が要る呼び出しでは **Approval を消費する前に**）、`RepositoryUseGate`（`TaskService.admit_repository_use`）で、Task 行の Lock のもとで**いま保存されている役割**に同じ Ceiling を掛けます（Working Set にない・試行の行がない Repo は `repository_role_unresolved`、役割が許さない呼び出しは `repository_role_insufficient`）。書き込み（`project.repo.write` / `project.pr.create`）と `execute` の Tool（Command は書き込めるが Backend には区別できないため）は、同じ Transaction でその試行の Repo を「変更あり」にします。読み取りは何も書きません。Gate が答えられなければ拒否します（変更を記録する呼び出しは `repository_write_unrecorded`、読み取りは `repository_role_unresolved`。既定の `FailClosedUseGate` は常に失敗します）。Approval の消費より前なので、Gate が拒否しても Human の 1 回限りの Approval は残ります（逆に、Gate を通った後で Approval が消費されなかった場合は、実行されていない呼び出しで Repo が「変更あり」になりますが、義務が増えるだけの側です）。完了条件（「[Working Set](#working-setissue-85)」）がこの記録を使います。
- **Working Set の Tool**（`task.working_set.add_referenced` / `set_working` / `set_target` / `downgrade_to_working` / `downgrade_to_referenced` / `remove`）は、`working_set_repository` 引数（Working Set にまだない Repository も指せる正規形の UUID。Scope の判定からは外れる）を 1 つだけ必須で持ち、ほかの対象の引数を持てません。この引数と `project.task.working_set.manage` は、互いにこの Tool の組でしか使えません（登録時に `ValueError`）。判定は、Task の Project への `project.task.working_set.manage` と、`WorkingSetRegistrations`（`RepositoryService.working_set_acl`、既定は `FailClosedRegistrations`）が返す登録済みの ACL による Repository 資源への代理の Capability の AND です。実行は `WorkingSetExecutor` が `TaskService.change_working_set` を呼び、判定に使った役割（Scope の役割）と保存された役割が違えば `WorkingSetConflictError` で何も変えません。

### Credential

- **平文は Agent の引数にも結果にも入れません。** 使うときは不透明な handle だけで、handle を解決して Credential を付けるのは Executor（Backend 内部）です。Tool の引数が handle であり、その handle が Task の使える handle に入っていることを Broker が確認します（`credential_out_of_scope`）。
- **handle は、使える Host に束縛されています。** `TaskScope.credential_handles` は `{handle: その Credential の使える Host の集合}` です。同じ呼び出しが触れる Host のどれかがその集合に含まれなければ `credential_out_of_scope`（DENY。承認では許可できません）。Task が両方の Host に触れられても、GitHub の handle を別の Service へ送る呼び出しは通りません。Host のない呼び出し（何も送らない）には影響しません。
- 引数の文字列に Credential の平文があれば `DENY` します。形のわかる Format: GitHub（`ghp_` など、`github_pat_`）、GitLab、`sk-` の Key、Stripe、AWS の Key ID、Google の API Key と OAuth Token、Slack の Token と Webhook、npm、PyPI、Hugging Face、SendGrid、Docker、DigitalOcean、JWT、Bearer / Basic、PEM / PGP の秘密鍵、`user:password@` 付きの URL。
  Token は Key 名に連結していても（`MYTOKEN_ghp_...`、`OPENAI_API_KEY_sk-...`、`key_AKIA...`）検出します（`_` の直前は英数字でなければよい。`disk-...` のような単語の途中は一致させません）。Zero-width 文字や全角文字で隠した形も検出します。
  ソースコードで普通に出る `password = "..."` は引数では拒否しません（Agent がコードを書けなくなるため）。
- **結果は、返す前と Log へ出す前に Redact します。** 検出した Credential のほか、`.env`・JSON・YAML・ini・`--password x` の代入の形（`DB_PASSWORD=...`、`AWS_SECRET_ACCESS_KEY=...`、`{"db_password": "..."}`。Key 名の前後に語が付いてよく、引用符つきの値は空白を含めて）は**値だけ**を `[REDACTED]` にします（Key 名は残ります）。Dict の Key 自体も Redact します。
  `password` / `token` / `api_key` / `secret` / `authorization` / `credential` などを含む Key の下の、数値・bool 以外の値は中身によらず置き換えます。JSON のデータでない Object（`repr` に何が入るか分からないため）は固定の Marker（`[UNSUPPORTED]`）です。
  1 つの結果は読み取りに上限（100,000 値、4,000,000 文字）があり、超えた分は `[TRUNCATED]` 1 つになります（200 万要素の List の Redact に 8.9 秒かかった問題への歯止め）。
  Dict の Key の文字も同じ文字数の上限に数えます。上限に収まらない最初の Key は、折り畳みも走査もせず（巨大な Key 1 つで上限を超える仕事をさせないため）、その Value とそれより後の要素も読まずに、`[TRUNCATED]` 1 つにして読み取りを終えます（Key の文字数がちょうど上限に収まるものは、これまでどおり読みます）。
- 平文を返す Tool（`returns_credential_plaintext=True`）は、登録しても**常に** `credential_plaintext_denied` です。Approval を渡しても変わりません。
- **限界:** 検出は形のわかる Format と代入の形だけの Best Effort で、すべての Secret を見つけることはできません（値が別の行にある YAML、Encode された Secret など）。本来の防御は、Credential を Agent の Context に入れない構造（handle のみ）です。

### Approval

`APPROVAL` / `STRONG_APPROVAL` の呼び出しは、まず `NEEDS_APPROVAL`（`approval_required` / `strong_approval_required`）を返し、**Approval の要求を作ります。** 同じ呼び出しの要求がすでに開いていれば、それを返します（`approval_pending`）。
人が承認したあと、`request(call, approval_id=...)` で使います。

| 段階 | 内容 |
| --- | --- |
| 承認者に見せるもの | 呼び出しの**全引数**を名前つきで（`summary`）。値は Redact・制御文字と方向制御文字を `\uXXXX` に Escape し、256 文字で切ります（切ったものには全長と SHA-256 の先頭 12 桁が付き、Hash が束縛するのは全文です）。**読める `summary` がない呼び出し（引数がない Tool）の承認は開かず**、`approval_not_displayable` にします |
| Hash | `call_hash` は Tool、**正規化した**引数、Task、Requester（User と Agent）の SHA-256。同じ呼び出しの別の書き方は同じ Hash、引数を 1 つ変えれば別の Hash。別の Task・User・Agent の同じ呼び出しは別の承認になります |
| 件数 | (Task, User) ごとに Open な（pending と、承認済みで未使用の）承認は `max_pending_approvals`（既定 10、1〜100）まで。超えたら `approval_limit_reached`（Event も行も作りません）。同じ呼び出しの再要求は数えません。(Task, User) の Advisory Lock で直列化するため、並行 Request でも超えません |
| 却下の後 | 却下した呼び出しは `rejection_cooldown`（既定 5 分、1 分〜24 時間）の間 `approval_cooldown`。引数を 1 つ変えれば別の呼び出しですが、件数の上限が量を抑えます |
| 単回 | 承認は 1 回だけ使えます（実行が失敗しても消費済みです）。`UPDATE ... WHERE status = 'approved' AND expires_at > now AND`（Task、**Task の Run**、Agent、User、Tool、Level、Hash がすべて一致）の 1 文で消費するため、同時に何個の呼び出しが来ても 1 つだけが成功します（再利用は `approval_already_used`） |
| 期限 | 作成から `approval_ttl`（既定 1 時間、1 分〜24 時間）。期限ちょうども期限切れです。期限切れは `approval_expired` |
| 別の呼び出し | 引数・Tool・Task・Agent・User・Level のどれかが違えば `approval_mismatch`（承認は消費されません） |
| 別の Run | 同じ呼び出しでも、承認を求めた Run（`tool_approvals.task_attempt` / `task_retry_count`）と違う Run の Worker は使えません（`approval_superseded`。承認は消費されません）。下の「Task の終了と承認」の「Run への結びつけ」 |
| 承認できる人 | Agent が働いている **User 本人だけ**（`ApprovalService.approve / reject`、引数は人間の `Principal`）。Agent 自身の ID は `self_approval`。他の人は Admin / Owner でも、存在を教えず `not_found`（Audit には `not_authorised`）。DB の CHECK 制約も、承認者が委任元 User であること、Agent が User と別であることを保証します |
| `STRONG_APPROVAL` | 承認のとき `StepUpVerifier.verify(user_id, approval_id)` が**明示的な `True`** を返す必要があります（PAW-023 が `PasskeyApprovalStepUp` を実装。渡さなければ既定は Fail Closed）。Verifier がない、`False`、例外、Timeout、`True` 以外の答えは `step_up_required` で、承認は保留のままです。Store の `decide` も `step_up_verified` を受け取り、Step-up なしには強い承認を保存しません（`step_up_verified` の列と CHECK 制約。Store を直接呼ぶ側にも効きます） |
| 取り消し | `ApprovalService.revoke`。委任元 User と、Admin / Owner（権利を減らす方向だけなので代われる）。pending・承認済みで未使用の承認だけ。Task の終了での取り消しは、下の「Task の終了と承認」。使うときは `approval_revoked` |
| 使うとき | 認可・Scope・Budget を**もう一度**判定します。承認は権限を広げません。拒否された使用は承認を消費しません |

`ApprovalService` は Broker と**別の Object**です。Agent の Runtime へは Broker（または Runner）だけを渡し、`ApprovalService` は渡さないでください（渡さなくても上の規則が守られますが、それが最初の防御です）。

**人の判断（承認・却下・取り消し）の Store 呼び出し、そして Broker が呼ぶ要求と使用も、時間で区切ります。** 独立 Review が、接続は受け付けるが Query に答えない PostgreSQL に、`approve` / `reject` / `revoke` の照会（`get`）と更新（`decide` / `revoke`）が無期限に待たされ、承認の HTTP 要求と Pool の枠が塞がると指摘しました（`revoke_task`・Step-up・Listener・Audit は区切られていました）。Pool の Session の Query を `asyncio.timeout` で取り消しても、サーバが取り消しを確認しないため約 10 秒かかり、期限になりません（実測）。そこで 2 段にしました。

1. `ApprovalService` は、1 回の操作の Store 呼び出し（照会と更新）を**1 つの期限 `timeout_seconds`** で区切ります。期限は操作の開始時に 1 回だけ数え、各呼び出しには残りを渡します（呼び出しごとに数え直すと、1 回の操作が 2 倍かかります）。使い切った後は次の呼び出しを始めません。期限になれば型付きの結果 `ApprovalOutcome.UNAVAILABLE` を返し、型名だけを Log に残します（Audit 行は、照会に成功して更新まで進んだ場合に `unavailable` で残ります）。Step-up は自分の期限を持つので、この期限には数えません。
2. `PostgresApprovalStore` の `get` / `decide` / `revoke` は、Pool を使わない**中断可能な接続**（`Database.fetch_abortable`）で、変更と履歴の行を 1 つにした CTE の **1 つの Statement**（原子的）として実行し、`decision_timeout_seconds`（既定 3 秒）で Socket を閉じます。拒否の理由を説明する読み取りや、期限切れの印付けが要る呼び出しは、それらと**1 つの期限**を分け合います。

期限を過ぎた Statement は、Server 側では続きが実行されることがあります（`revoke_task` と同じ）。ただし 1 つの Statement なので、承認の行と履歴の行は**両方が反映されるか、どちらも反映されない**かで、部分的な状態にはなりません。呼び直すと真の状態が返ります（反映済みなら `not_pending` / `not_open`）。
Test（人の判断）: `tests/test_tools_approvals.py` の `DecisionDeadlineTest`（応答しない Store、1 つの期限、Step-up は数えないこと、型名だけの Log）、`tests/test_tools_postgres.py` の `StalledServerTest`（応答しない Server）、`DecisionStatementsShareOneDeadlineTest`（Statement ごとの残り時間）、`DecisionDeadlineTest`（行の Lock で Statement を止め、期限で `unavailable` を返すこと。Statement が Server に届いて Lock を待っていることを `pg_stat_activity` で確かめてから期限を待ちます。放棄した Statement の結果は、時間の余裕ではなく順序で決まる 2 つの場合を別々の Test にしています。期限の後に行の Lock を放して反映させる場合（Statement を実行した Server の Process が終わってから状態を読み、承認と履歴が揃うこと、呼び直すと `not_pending` / `not_open` が返ることを確かめます。Lock の待ちが無くなった時点では Commit の途中でありうるため、そこでは読みません）と、接続を確立できず Statement が Server に届かない場合（承認は `pending` のまま、呼び直すと決定できます）です）。

**Broker が呼ぶ `open_request`（要求を開く）と `consume`（使う）も、同じ方法で区切ります。** 独立 Review が、この 2 つが Pool の Transaction で動くため、接続は受け付けるが応答しない PostgreSQL や Lock 待ちでは、Broker の `asyncio.timeout` を超えて待たされ（約 10 秒）、Pool の枠も塞ぐと指摘しました。2 つとも複数の Statement が要ります（`open_request` は (Task, User) ごとの advisory lock、Task の行の `FOR SHARE`、期限切れの印付け、前の Run の取り消し、重複・Cooldown・件数の確認、挿入、`consume` は Task の行の `FOR SHARE` と更新）。1 つの CTE にはできません。READ COMMITTED では Statement が Lock を待つ**前**に Snapshot を取るので、advisory lock の下の件数の確認が古い値で決まり、上限を超えるからです。そこで:

- `Database.transact_abortable`（新規）が、`fetch_abortable` と同じ**中断可能な接続**（Pool を使わない。空き待ちと実行が**1 つの期限**を共有。期限、呼び出し側の Cancel、`dispose()` で Socket を閉じる）の上で、**1 つの `BEGIN` / `COMMIT`** の Transaction を実行します。`PostgresApprovalStore.open_request` / `consume` は、上の規則を生の SQL にして（Statement は 1 つずつ別のまま）これで実行し、`transaction_timeout_seconds`（既定 3 秒）で呼び出し全体を区切ります。`open_request` が競合で再試行する分も、この期限を共有します。時間切れは `TimeoutError` で、Broker は型付きの `approval_unavailable`（Log は型名だけ）にします。Broker の `asyncio.timeout` が先に来ても同じです（Cancel も Socket を閉じるので、約 10 秒待ちません）。
- **打ち切られた Transaction は、全部か何もか**です。Server は閉じた接続しか見ず、次の Statement も `COMMIT` も受け取らないので、Transaction を巻き戻します（承認の行、履歴、取り消しの全て）。`COMMIT` の最中に打ち切られたときだけ、反映されたかどうかが分かりません。呼び直すと分かります（要求は `EXISTING`、使ったものは `already_used`）。使う側は失敗（Fail-closed）に倒れます（承認が使われたのに Tool が動かないことはあっても、その逆はありません）。
- **Server にも上限を伝えます。上限は Transaction 全体にかけます。** Lock を待っている Backend は、閉じた Socket に気づきません（送るものができるまで気づかない）。そのままだと、打ち切られた Transaction が Lock の持ち主が終わるまで待ち続け、取った advisory lock と Server の接続を持ち続けます。そこで Transaction の最初の Statement で `SET LOCAL transaction_timeout` を、その時点の残り時間に `_SERVER_GRACE_SECONDS`（1 秒）を足した値にします（呼び出し側の期限が必ず先に来て `TimeoutError` になり、Server の側は少し後に自分で手を引きます）。`transaction_timeout` は Transaction の開始から数える 1 つの時計で、その間に走っている Statement が Lock を待っていても、Statement の合間でも、`COMMIT` の最中でも、時間が来れば Server がその Session を終わらせ、Lock を手放します。
  独立 Review（第 6 回）が、最初は `lock_timeout` / `statement_timeout` を Transaction の**開始時**に「残り時間 + 1 秒」で 1 回だけ設定していたため、前の Statement が期限の大半（例: 3 秒のうち 2.9 秒）を使った後に Lock を待つ Statement は、そこからまた約 4 秒、Server に残れると指摘しました（`lock_timeout` / `statement_timeout` は Statement ごとに数え直される）。事実として確かめ、再現しました（旧実装は期限の 2.5 秒に対し 5.8 秒後に Backend が残っていた。新しい実装は約 3.5 秒 = 期限 + 1 秒）。`lock_timeout` / `statement_timeout` は同じ値の予備として残します（`transaction_timeout` 以上なら Server は長い方を無視するので、短くしません）。
  採らなかった案: Statement の直前ごとに残り時間から上限を設定し直す。`work` が使う接続を包み、Statement ごとに余分な往復が要り、Statement の合間と `COMMIT` は覆えず、包みを通らない実行があると漏れます。`transaction_timeout` は 1 つの設定で全部を覆います。**この経路（`transact_abortable`。承認の要求と使用）に必要な Server は PostgreSQL 18 以上です（human 決定済み 2026-09-25。Decision 0006（Approved）に記録）**（README と CI は `pgvector/pgvector:pg18`、Test は 18 の実 DB で動かしています。承認済みの Decision 0003 は major version を決めていませんが、この経路の下限は Human が 18 と決めました）。17 は `transaction_timeout` を知っていますが Test も保証もしません。16 以下は `transaction_timeout` を知らず、Transaction は最初の Statement で失敗します（弱い上限で動き続けず、Fail-closed になります）。起動時の Version 確認はありません。
  Test: `tests/test_db_transact_abortable.py` の `test_a_later_statement_cannot_outlive_the_deadline_by_the_whole_limit`（1 つ目の Statement が期限の大半を使い、2 つ目が握られた advisory lock を待つ。Backend が期限 + 猶予の少し先までに Server から消えること）と、`test_the_server_is_told_to_stop_waiting_shortly_after_the_caller`（3 つの設定の値）。

Test（要求と使用）: `tests/test_tools_postgres.py` の `StalledServerTest`（応答しない Server に、Store と Broker が期限で返ること、Pool を使わないこと、Log に接続先を出さないこと。旧実装は 10.3 秒かかり失敗）、`RequestAttemptsShareOneDeadlineTest`（再試行が 1 つの期限を共有）、`TransactionDeadlineTest`（advisory lock と Task の行と承認の行を別の Transaction で Lock して止め、期限で返ること、打ち切られた Transaction が何も残さず、Lock の持ち主が残っていても Server の Backend が自分で去ること）、`tests/test_db_transact_abortable.py`（`Database.transact_abortable` の Commit・Rollback・打ち切り・Server 側の上限・Slot の共有・`dispose()`）。
限界: `history`（Test と診断が読む。どの Request の経路からも呼ばれない）は Pool の Session で動き、期限で区切っていません。中断可能な接続は呼び出しごとに接続を張るので、Pool の Session より重いです（承認の要求と使用は Tool 呼び出しごとに 1 回で、承認の Endpoint は低頻度です。接続数は Pool の大きさで抑えています）。

#### Task の終了と承認

**Task の終わりは 3 つ**です。`completed`（完了）、`failed`、`cancelled`（`paw_backend.tasks.TERMINAL_STATES`）。Task の状態に `expired` はなく、承認は自分の `expires_at` で失効します（期限後は `approval_expired`。期限切れは取り消しの対象にもなりません）。
`failed` と `cancelled` は Retry / Restart で再び動きます。

- **正常時:** `TaskService(listeners=[approval_service.revoke_on_task_end])` を配線すると、終了の遷移が Commit された**後**に、その Task の Open な承認（pending と、承認済みで未使用）を全部取り消します（`revoked`、reason `task_ended`）。3 つの終わりの全部を `tests/test_tools_postgres.py` の `TaskEndPathsTest` が、本物の `TaskService` と Table で確かめます。
- **取り消しに失敗したとき（Store の障害・応答しない Store）:** `revoke_task` / `revoke_on_task_end` は `ApprovalRevocationError` を**上げます**（以前は Log を出して `0`、つまり「Open な承認はなかった」と同じ戻り値でした）。`TaskService` は Listener の失敗を Log（型名だけ）に残し、Commit 済みの遷移は戻りません。**再試行する仕組みはありません**（`revoke_task` は冪等なので、後から呼び直せます）。
  **取り消しは時間で区切ります。** `TaskService` は Listener を `await` するので、接続は受け付けるが Statement に答えない PostgreSQL に取り消しが待たされると、遷移の Commit の後で、Cancel / Complete / Retry の要求が返らなくなります。
  そこで `PostgresApprovalStore.revoke_task` は、取り消しと履歴を **1 つの Statement**（CTE）にして、Pool を使わない**中断可能な接続**（`Database.fetch_abortable`）で `revoke_timeout_seconds`（既定 3 秒）以内に実行し、超えたら接続の Socket を閉じて `TimeoutError` を上げます。`ApprovalService.revoke_task` はさらに、Store の呼び出しも、取り消した承認 1 件ごとの照会（`get`）・Event・Audit 行も含めた**取り消し全体を、1 つの期限 `timeout_seconds` で**区切ります（開始時に 1 回だけ数え、承認ごとには数え直しません。承認が上限の 100 件あっても全体で `timeout_seconds` です）。時間切れは `ApprovalRevocationError` になります。取り消しが Store に保存された後で期限が来た場合（報告が間に合わなかった場合）も同じ例外ですが、承認は取り消し済みで（呼び直すと `0`）、まだ報告していない承認の Event と Audit 行は残りません（Log に「何件中何件」と出ます）。
  時間切れの Statement は、Commit されたかどうか分かりません（放棄された Statement が後で完了することがあります）。冪等なので、`revoke_task` の呼び直しで終わり、その間も Broker は終わった Task の承認を使わせません。`tests/test_tools_postgres.py` の `RevocationDeadlineTest` が、承認の行を別の Transaction で Lock して Statement を止め、Task の終了が返ることを確かめます。`tests/test_tools_approvals.py` の `TaskEndTest`（`test_the_whole_revocation_shares_one_deadline` ほか）が、呼び出し 1 回ごとには期限の内でも、合計が期限を超える Store・Listener・Audit で、期限に打ち切られることを確かめます。
- **だから、Broker が独立に止めます。** 承認を要する呼び出しは、承認を**開く**ときも**使う**ときも、`TaskActivityProvider.check(task_id, run)` が `ACTIVE` を答えたときだけ進みます（`run` は `TaskContext.run`）。終了した Task の承認は、Store がまだ `approved` と言っていても使えず（`task_not_active`）、消費もされません。終了した Task には新しい承認も開きません。Provider が失敗・Timeout・想定外の答えなら `task_state_unavailable`、Task が見つからなければ `task_unknown`（既定の `FailClosedTaskActivity` は常に不明: 本物の Provider を入れるまで承認を要する呼び出しは通りません）。
  `PostgresTaskActivity` は `tasks.state`、`attempt`、`retry_count` を、Pool を使わない中断可能な接続で読みます。答えは `ACTIVE` / `ENDED`（完了・失敗・取り消し済み。Run が違っても先にこれを答えます）/ `SUPERSEDED`（Task は生きているが、別の Run に替わっている）/ `UNKNOWN`（Task がない、状態が未知、カウンタが整数でない）です。
- **使うときの確認は、消費と同じ Transaction です。** 上の確認は、使う前の早い答え（理由がはっきりする）でしかなく、確認の後で終了の遷移が Commit されることがあります。Commit された後の取り消しと消費が競うと、消費が勝った承認は `consumed` になって取り消しに拾われず、終わった Task の破壊的な呼び出しが走ってしまいます。
  そこで Broker は `ApprovalStore.consume(..., require_active_task=True)` で使い、`PostgresApprovalStore` は**同じ Transaction の中で Task の行を `FOR SHARE` で読み直してから**消費します（`ACTIVE` でなければ何も消費せず `task_not_active` / `task_unknown`）。
  進行中の終了の遷移があれば、その Commit を待って新しい状態を読み、後から来た遷移は消費の Transaction の終わりを待ちます。使うことと終わりの順序は決まり、またぐことがありません（順序は `tests/test_tools_postgres.py` の `ConsumeRacesWithTaskEndTest` が、本物の Transaction を決まった順に動かして確かめます）。
  行の Lock には `tasks` への UPDATE 権限が要り、Application の Role は Task の状態を更新するために持っています（`tests/test_tools_postgres_roles.py`）。approval の理由（取り消し済み、使用済み、別の呼び出し）が言える場合は、Task の理由より先にそれを返します。
  `InMemoryApprovalStore` は Task を持たないので、`task_activity=` を渡したときだけ同じ確認を Store の Lock の中で行います（Test の代役。本番は `PostgresApprovalStore`）。
- **開くときの確認も、挿入と同じ Transaction です。** 独立 Review が、Broker が Task を `ACTIVE` と読んだ後、要求を挿入する前に終了の遷移が Commit されると、Commit の後で動く取り消しは何も見つけられず、その後に挿入された要求が終わった Task の承認として残ると指摘しました（`ApprovalService` はその要求を承認でき、Retry / Restart で Task が再び動いた後、Listener の取り消しより先に Worker が消費する窓ができます）。
  そこで Broker は `ApprovalStore.open_request(..., require_active_task=True)` で開き、`PostgresApprovalStore` は (Task, User) ごとの advisory lock の直後、**同じ Transaction の中で Task の行を `FOR SHARE` で読み直してから**挿入します。`ACTIVE` でなければ何も作らず、同じ呼び出しの既存の要求も返さず、`OpenOutcome.TASK_NOT_ACTIVE` / `TASK_UNKNOWN`（Broker では `task_not_active` / `task_unknown`）です。
  進行中の終了の遷移はその Commit を待って終了を読み、後から来た遷移は挿入の Commit を待つので、その遷移の後の取り消しは必ず挿入された要求を見つけます（順序は `tests/test_tools_postgres.py` の `OpenRacesWithTaskEndTest` が、本物の Transaction を決まった順に動かして確かめます。Lock の権限は消費と同じです: `tests/test_tools_postgres_roles.py`）。`InMemoryApprovalStore` は `task_activity=` を渡したときだけ、同じ確認を Store の Lock の中で行います。
- **Run への結びつけ（Retry / Restart の窓）。** 独立 Review（第 4 回）が、終了時の取り消しが失敗して承認が残った Task を Restart すると、Restart の Commit の後、Listener の取り消しが動く前の窓で、**新しい試行の Worker が Task の状態の確認（`ACTIVE`）を通り、前の試行の承認を消費できる**と指摘しました（再現した: 前の試行の承認で破壊的な呼び出しが `approval_consumed` になった）。`RESTART`（`failed` / `cancelled` → `queued`）の遷移と Listener の取り消しは別の操作で、Listener の失敗は誰も再試行しません。Retry も同じ窓を持ちます。
  そこで承認は**Run**に結びつきます。Run は Task Lifecycle の `paw_backend.tasks.TaskRun(attempt, retry_count)`（`TaskEvent.run` / `TaskSnapshot.run` の型。Broker に別のクラスはない）で、`tasks.attempt`（Restart が 1 増やす）と `tasks.retry_count`（Retry が 1 増やす）です。どちらも増えるだけで、Task の再開は必ずどちらか一方を変えるので、2 つの Run が等しいのは同じ Run のときだけです。
  - `tool_approvals` に `task_attempt`（1 以上）と `task_retry_count`（0 以上）の列があり（Migration `0031`。`NOT NULL`、CHECK 制約）、要求を作った Run が入ります。Trigger は、他の「何を承認したか」の列と同じく、この 2 列の書き換えも拒否します。`ApprovalBinding` と `NewApproval` と `ApprovalRecord` も `task_run` を持ちます。
  - **使う**とき、消費の `UPDATE` の `WHERE` に Run が入ります。`require_active_task=True`（Broker は必ずそうします）では、同じ Transaction で `tasks` の行を `FOR SHARE` で読み、`state` が終了でなく、かつ**`attempt` と `retry_count` が束縛した Run に一致する**ことを確認します。**Listener が動いたかどうかに依存しません**（Listener が取り消せていなくても、前の Run の承認は使えません）。Retry / Restart の遷移が進行中なら、その Commit を待って新しい Run を読みます。
  - 結果: 承認を求めた Run より後の Run の Worker が使うと `approval_superseded`（Store の `ConsumeOutcome.SUPERSEDED`。承認は消費されず `approved` のまま）。Task の現在の Run でない Run の Worker（Restart で置き換えられた古い Worker）は、要求も使用も `task_superseded`（`TaskActivity.SUPERSEDED`）。承認そのものの状態（取り消し済み・使用済み・却下・期限切れ・別の呼び出し）が言える場合は、Run の理由より先にそれを返します（承認が使えるはずだったのに Run が違うときだけ、Task の側の理由 `task_superseded` / `task_not_active` か、`approval_superseded` を返します）。
  - **開く**とき（`require_active_task=True`）も、Task の行を読んだ Transaction の中で、要求の Run が Task の現在の Run であることを確認してから挿入します（`open_request` は `OpenOutcome.TASK_SUPERSEDED`）。そして**同じ Transaction の中で、その Task の、別の Run の Open な承認を取り消します**（システムによる取り消し。履歴に `revoked` が残ります）。それらは使えず、残していると、開いている承認は呼び出しごとに 1 つという制約のために、新しい Run が同じ呼び出しを求められなくなるためです。この取り消しは Listener の失敗を補います（Audit 行は書きません。Listener が書く `task_ended` の行は、Listener が動かなかったので存在しません。履歴 `tool_approval_events` には残ります）。他の Task の承認と、現在の Run の承認には触れません。件数の上限（`max_pending_approvals`）にも、前の Run の承認は数えません（取り消した後に数えるため）。
  - `TaskActivityProvider.check` は `(task_id, run)` を受け取ります（以前は `task_id` だけ）。`InMemoryApprovalStore`（Test の代役）は Provider にこの Run を渡し、同じ規則を守ります。
  - **限界:** `TaskContext.run` は Orchestrator が Worker の開始時の Task（`TaskSnapshot.attempt.number`、`TaskSnapshot.retry_count`）から作ります。Broker は渡された Run を信頼します（他の Context の値と同じ）が、その Run が Task の現在のものでなければ、上のとおり拒否します。`require_active_task` なしで Store を直接呼ぶ側は、Run の照合を受けません（承認の Run と束縛の Run の一致だけ）。DB の Trigger は `tasks` を読みません（Task の生涯と結びつけないため）。
  判断の理由は [Decision 0006](../../docs/decisions/0006-tool-broker-policy.md) の「9. Task の終了と承認」（Approved）。
- **期限は、Lock を取った後の時刻で判定します。** 独立 Review（第 6 回）が、`consume` が呼び出し側の `now` を、Task の行や承認の行の Lock を待つ**前**に受け取ったまま `expires_at` と比べると指摘しました。期限の直前に使い始めて Lock を待ち、その間に期限が過ぎても、待つ前の `now` では条件が通り、期限切れの承認が `consumed` になって破壊的な呼び出しが走ります（`open_request` も、待った間に期限が切れた承認を「既にある」として返し、件数に数えていました）。事実として確かめ、再現しました（Lock を握った別の Transaction と、進めた時計で。旧実装は `consumed` / `existing`）。
  `PostgresApprovalStore` は、**Lock を全て取った後に**時刻を読み直します。`consume` は Task の行（`FOR SHARE`）の次に、承認の行を `SELECT ... FOR NO KEY UPDATE` で自分で Lock し、待ちが終わってから時刻を読み、その時刻で消費の `UPDATE`・期限切れの印付け・説明（`diagnose_consume`）を判定します。`open_request` は advisory lock と Task の行の後に読み、期限切れの印付け、前の Run の承認の取り消し、Open な件数の数え方に使います。
  「読み直した時刻」は、**呼び出し側の `now` に、その呼び出しが始まってから経った時間（単調時計）を足したもの**です（`PostgresApprovalStore(monotonic=...)`。既定は `time.monotonic`、Test は手で動かす時計を渡します）。理由は 2 つです。(1) 期限を比べる時計は、`expires_at` を付けた Application の時計 1 つだけにします（上の「期限は Application の時計で比較する」。Database の絶対時刻と比べると、時計のずれと、固定の時刻を使う Test が混ざります）。(2) 単調時計は戻らないので、待った分だけ**期限を短くする向きにしか働きません**。`created_at` と却下の Cooldown は、要求した時刻（呼び出し側の `now`）のままです。使用の時刻（`consumed_at`、履歴）は、判定した時刻です。Database の時計での期限は「後続の課題」のままです。
  Test: `tests/test_tools_postgres.py` の `ExpiryAfterLockWaitTest`（Task の行・承認の行・advisory lock を別の Transaction で握って呼び出しを止め、止まっている間に時計を動かし、離す。期限の 1 秒前は使えて、期限ちょうどは使えないこと、時計を注入しない実時間でも同じこと、開く側の印付け・件数・前の Run の取り消し）。
- **再び動く Task:** Retry / Restart（終了状態からの遷移）でも Listener は Open な承認を取り消します。終了時の取り消しが失敗して残った承認は、再開した Task では使えず（上の Run で）、新しい承認を求め直します。
- **範囲と限界:** 承認を要しない呼び出し（`AUTO` / `SCOPED_AUTO`）は Task の状態を見ません（終わった Task へ呼び出しを渡さないのは Orchestrator の責務です）。消費より前に決まった使用は有効です（消費の後に Task が終わっても、実行中の呼び出しは Task の `stop_now` / `cancel` が止めます。Executor の中の確認は Executor の責務です）。
  判断の理由は [Decision 0006](../../docs/decisions/0006-tool-broker-policy.md) の「9. Task の終了と承認」（Approved）。

**永続化（決定）: PostgreSQL に保存します。** 理由: 承認は Task が `waiting`（承認待ち）の間、Backend の再起動をまたいで残る必要があり（要件は Client の切断後も状態を保持）、
単回・期限・二重承認の保証は複数の Process が同じ行を更新できる Database でこそ成り立つためです。Audit Sink だけに書く案は、状態の読み出しも排他もできないため採りませんでした。

| Table | 内容 |
| --- | --- |
| `tool_approvals` | 承認の現在の状態（`pending` / `approved` / `rejected` / `consumed` / `revoked` / `expired`）、Task・**Task の Run（`task_attempt`、`task_retry_count`）**・Project・Agent・User、Tool、Level、`call_hash`、型つきの対象（正規化した Path / Host / Project）、**`summary`**、期限、`step_up_verified`、取り消した人と時刻 |
| `tool_approval_events` | Append-only の履歴（`requested`（`summary` つき）/ `approved` / `rejected` / `consumed` / `revoked` / `expired`） |

- 開いている承認は Exact な呼び出しごとに 1 つ（`call_hash` の Partial Unique Index）。Task、Project、Agent、User の ID に Foreign Key はありません（`task_events` と同じ方針）。
- 状態の変更と履歴の行は同じ Transaction です。期限切れは、変更しようとした時に `expired` へ移し、履歴に残します。
- `ApprovalListeners`（`ToolBroker(listeners=[...])`、`ApprovalService(listeners=[...])`）は、要求・承認・却下・消費・取り消しが保存された**後**に `ApprovalEvent`（ID と Enum だけ）を受け取ります。Task を `waiting` にする Orchestrator の接続点です。Listener の失敗や遅延は承認を失敗させず、例外の型名だけを Log に残します。
- テスト用に `InMemoryApprovalStore`（`approval_memory.py`。同じ規則。件数の上限つき。本番用ではありません）があります。両方の Store に同じ Test（`tests/tools_store_contract.py`）を実行します。

**DB が守る規則（Migration 0031）。** Application の Bug や侵害でも、次は Database が拒否します（Trigger はすべて `ENABLE ALWAYS`で、`session_replication_role = replica` でも効きます）。

- 承認の行は `pending` で作る（それ以外の INSERT を拒否）。
- 状態の変更は `pending` → `approved` / `rejected` / `revoked` / `expired` と `approved` → `consumed` / `revoked` / `expired` だけ。それぞれが自分の列だけを変える。Replay（`consumed` → `approved`）、`expires_at` の延長、`call_hash` / Tool / Level / 対象 / `summary` / Task の Run の書き換えは拒否。
- 承認・履歴の DELETE と TRUNCATE、履歴の UPDATE は拒否。
- CHECK 制約: 承認者は委任元 User だけで Agent ではない、強い承認は Step-up つき、`summary` は 1〜16 件の配列、`task_attempt` は 1 以上・`task_retry_count` は 0 以上（`tasks` の列と同じ）。

**Application の Role の権限（Migration の末尾の 1 ブロック）。** `PUBLIC` には何も与えません。`PAW_APP_DATABASE_ROLE` があれば、`tool_approvals` に SELECT・INSERT と**状態の列だけ**の UPDATE、履歴に SELECT・INSERT だけを与えます（DELETE・TRUNCATE・識別する列の UPDATE はなし）。
非 Superuser の Role で、書き換え、Replay、TRUNCATE、Trigger の無効化、他人を承認者にする UPDATE を試して拒否されることを Test しています（`tests/test_tools_postgres_roles.py`）。起動時の診断（`warn_about_loose_privileges`）は、承認の 2 つの Table への過剰な権限（Owner、全体の UPDATE、DELETE、TRUNCATE）と不足（INSERT できない、または `tool_approvals` の状態の列の UPDATE が 1 つでも欠けている）を警告します。状態の列は、`PostgresApprovalStore` が更新する 7 列（`status`、`approver_id`、`decided_at`、`step_up_verified`、`consumed_at`、`revoked_at`、`revoked_by`。`authz/diagnostics.py` の `APPROVAL_STATE_COLUMNS`）で、「どれか 1 列でも UPDATE できる」（`has_any_column_privilege`）では足りません（`INSERT` と `UPDATE(status)` だけの Role は、要求は書けても、承認・消費・取り消しの遷移が権限エラーになるためです）。列のリストが Store の SQL と Migration の権限に一致することは `tests/test_tools_diagnostics_columns.py` が確認します。

**承認と消費の Role の分離（実装しない。理由）。** Agent 側の Process が承認できない、を Database の権限で保証するには、承認する Process と Agent 側の Process が別の Role で接続する必要があります。
今の構成は Application の Role が 1 つで、その Role は合法な遷移（`pending` → `approved`）を実行できるため、**Application の Process が侵害されれば、その User の名前で承認を書ける**（承認者は委任元 User でなければならず、強い承認は `step_up_verified` を偽るだけ）ことは、Database では防げません。
分離には、承認の Endpoint 用の別 Role（と、その接続を持つ別 Process）が要ります。認証（PAW-022）と Step-up（PAW-023）の Endpoint ができる時に、承認の Endpoint だけが `UPDATE (status = 'approved' ...)` を実行できる構成（別 Role、または `SECURITY DEFINER` 関数）へ進めてください（Decision 0006 の後続の課題）。それまでは、**Agent の Runtime に Application の Role の DB 接続を渡さず、Broker だけを渡すことが前提条件です**（Decision 0006 で承認）。分離は PAW-022 / PAW-023 の受け入れ条件に入っています。

### Task の間の許可（「このタスクの間は許可」、Decision 0085、Approved）

[Decision 0085](../../docs/decisions/0085-task-scoped-tool-approval-grant.md)（**Approved**。推奨どおりに実装）。承認を求められた本人が「このタスクの間は許可」で答えると、`ApprovalService.approve_for_task` が、その承認を承認し、**同じ Transaction で** Grant（`tool_task_grants`、Migration `0193`）を作ります。Broker は以後、同じ Task の**同じ Run**・同じ Agent・同じ本人・同じ Tool で、Scope の状態と引数が**同じか狭い**呼び出しを、人に聞かずに通します（`task_grant_applied`）。

- **同じか狭い**（`tools/grant_pattern.py` の `GrantPattern`）: Path は同じかその下（`/` の区切りで比べる）、Query のない URL は同じかその下（`scope.url_within`）、Query のある URL・Host・Project・Repository・文字列・整数・真偽値は完全一致（文字列などは SHA-256 だけを保存）、省略できる引数はあるかないかも同じ。Scope の状態は `in_scope` ⊂ `host_out_of_scope`。
- **対象外**（`grantable`）: `STRONG_APPROVAL`、`destructive`、`credential-use` と Credential の handle の引数、`network` と `write` の両方（外部送信）、Working Set の Tool、`admin.*` / `owner.*` と Project の設定・Member・Agent Policy・Lifecycle・Repository の追加などの Capability。Broker は承認を開くときに型を `tool_approvals.grant_pattern` に保存し（NULL は対象外）、Web はそれが真のときだけボタンを出します。
- **毎回の検査はそのまま**: Policy・認可・Path・Budget・Lease・Working Set の役割（`admit_repository_use`）は Grant があっても毎回通します。Grant は人のクリックの代わりにだけなります。
- **期間**: Grant の Run の間だけ。`PostgresTaskGrantStore.use` は、Task の行を `FOR SHARE` で Lock して、Task が動いていて Run が Grant の Run であることを、使用の行（`tool_task_grant_uses`）の挿入と同じ Transaction で確かめます。Task の終了の Listener（`revoke_task`）は Open な承認と一緒に Grant も取り消します（記録のため。失敗しても上の確認で使えない）。(Task の Run, User) ごとの有効な Grant は 20 まで（`max_task_grants`、Advisory Lock で直列化）。
- **記録**: 使うたびに、Broker の判断の行（`tool.<name>`、`task_grant_applied`）と、Grant の ID を Resource にした `tool.approval.grant.use` の行（同じ Correlation ID）。後者が書けなければ実行しません（`audit_unavailable`）。作成と取り消しも `tool.approval.grant` / `tool.approval.grant.revoke`。
- **取り消し**: `ApprovalService.revoke_grant`（本人と Admin / Owner。他の人には `not_found`）。取り消しと使用は Grant の行の Lock で順序づけます。
- **Grant が読めない・使えないとき**は、毎回の承認に戻ります（人に聞く向き）。Task が終わった・Run が替わった・Repository の利用が拒否された・Audit が書けないときは拒否します。
- **Migration `0193`**: `tool_approvals.grant_pattern`（Trigger で変更を拒否、Application の Role に UPDATE なし）、`tool_task_grants`（作成は `active` だけ、変更は `active` → `revoked` だけ、DELETE / TRUNCATE は拒否）、`tool_task_grant_uses`（追記のみ）。Application の Role は Grant に SELECT・INSERT・状態の列の UPDATE、使用に SELECT・INSERT。
- **いま本番で効く範囲**: 本番の Registry の Tool（Working Set の変更）はすべて対象外なので、`APPROVAL` の Tool が登録されるまで、ボタンは出ません。

Test: `tests/test_tools_task_grants.py`（型・対象外・Broker・Service。In-memory）、`tests/test_task_grants_postgres.py`（PostgreSQL の Store: 承認と Grant の 1 Transaction、Run と終了、並行での上限、Trigger）、`tests/test_task_grants_api.py`（HTTP）。

### Audit

すべての判定を既存の `AuditSink` に記録します。**ID と Enum だけ**で、引数、対象、結果、Model が書いた文字列は入りません。

| 項目 | 値 |
| --- | --- |
| `action` | `tool.<登録済みの Tool 名>`。登録されていない名前は `tool.unknown`（名前は保存しません）。承認は `tool.approval.approve` / `tool.approval.reject` / `tool.approval.revoke` |
| `resource_kind` / `resource_id` | Tool の呼び出しは `task` / Task の ID、承認は `tool_approval` / 承認の ID |
| `actor_id` / `agent_id` | 委任元 User / Agent（承認の記録では承認・却下・取り消した人、`agent_id` なし。Task の終了による取り消しは `actor_id` なし、reason `task_ended`） |
| `decision` / `reason` | `allow` / `deny` と `BrokerReason` の値。`AuditEvent.decision` は 2 値のため、承認待ちは `deny` + `approval_required`、承認を使った実行は `allow` + `approval_consumed`。実行後に `executed` / `execution_failed` の行を追加 |
| `correlation_id` | 呼び出しごと。同じ呼び出しの PAW-025 の認可の行と共通 |

`ToolCall` でない入力（帰属する Task も User も Agent もない）は、Audit の行を作らず Log（型を含まない固定の文）だけに残します。

Tool の実行を伴う記録（許可と実行後）は Fail-closed で、許可を記録できなければ拒否します。承認の承認・却下は外部の状態を変えないため、記録の失敗は Log（型名だけ）に残し、承認は有効なままです（変更と同じ Transaction の `tool_approval_events` が消えない記録です）。

### 差し込み口

| Protocol | 実装 | 既定 |
| --- | --- | --- |
| `ToolExecutor.execute(invocation)` | 各 Tool の実装（別 Issue） | なし（`ToolRunner` に必須）。契約は下の「Executor の契約」 |
| `BudgetProvider.check(task_id, tool)` / `charge(task_id, run, tool)` | PAW-033（`TrackerBudgetProvider`） | `FailClosedBudgetProvider`（予算なし = 予算が必要な Tool は拒否）。`check` は何も消費せず、同時の呼び出しは上限を少し超えうる。厳密な上限には PAW-033 が原子的な予約を追加する。`charge` は呼び出しが実行された Run（`TaskContext.run`）を受け取り、その Run の分としてだけ記録する（Issue #126） |
| `LeaseVerifier.check(task_id, lease)` | Deployment（`QueueLeaseVerifier(queue)`、Issue #126） | `FailClosedLeaseVerifier`（Lease は不明 = 全ての呼び出しを `lease_unavailable` で拒否） |
| `StepUpVerifier.verify` | PAW-023（`PasskeyApprovalStepUp`） | `FailClosedStepUp`（Step-up の承認はできない） |
| `TaskActivityProvider.check(task_id, run)` | Deployment（`PostgresTaskActivity(database)`） | `FailClosedTaskActivity`（Task は不明 = 承認を要する呼び出しは拒否） |
| `PathResolver.resolve` | Deployment | `RealpathResolver`。`LexicalPathResolver` は Symlink のない環境の Test 用 |

`ToolRunner(execution_timeout=)` の既定は 600 秒（最大 24 時間。`None` は不可）。実行後の記録（Audit と Budget の Charge）は `finally` の中で、専用の Task として実行し、`ToolRunner` がその Task を保持して終わるまで待つため、Task が Cancel されても、実行後の処理が失敗しても残ります。記録が終わる前に届いた Cancel（Audit や Budget の Adapter が遅い間の Cancel、繰り返しの Cancel を含む）は、記録が終わるまで保留して、その後に `CancelledError` として伝えます（`asyncio.timeout` は `TimeoutError` になります）。`asyncio.shield` だけでは、Cancel が届いた時点で `run` が戻り、記録は誰も待たない背景の Task として残って、Event Loop の終了で Cancel されえました。待ちは Broker の Timeout（Audit の書き込みと Charge のそれぞれ）で有界です。Event Loop の終了時に全 Task を Cancel する場合（`asyncio.run`）は、記録の Task も Cancel されるため、防げません。（`tests/test_tools_runner_accounting.py`）

Adapter は Broker / Runner / Service の生成時に検査します（Async Method か、必要な引数の数か）。間違った Adapter は生成時に `TypeError` です。

### Executor の契約

Broker は呼び出しの**前**に判定します。次は、実際に実行する Executor（別 Issue）が守ることを前提にしています。

- **File**: `TaskScope.path_roots` の外へ Symlink をたどらずに開く（`openat2` の `RESOLVE_BENEATH`、`O_NOFOLLOW` など）。Broker の Symlink の確認は呼び出しの前で、確認後に変わりうる（TOCTOU）。
- **Network**: `ToolInvocation.arguments` の URL の Host に接続する。**Redirect は自動でたどらず**（たどるなら、移動先の Host を Task の Host と handle の使える Host で再確認する）、**DNS は接続時に引いた IP を確認する**（DNS Rebinding、Loopback・Private・Link-local への接続の拒否）。Broker は名前を字句で確認するだけで、名前が指す IP は見ません。
- **Credential**: handle を解決して付けるのは Executor だけ。handle が使える Host にだけ Credential を付ける。平文を結果や Log に出さない（出ても Runner が Redact する）。
- **Memory / Project の ACL**: Project や Memory を読む Tool は、Broker が確認した Project の Scope の中だけを、PAW-040 の ACL 条件（`readable_memory_versions`）つきで読む。Broker は Project の Scope を確認するが、Memory 単位の ACL は Tool の中の責務。
- **TaskContext は呼び出しごとの新しい Snapshot**: Orchestrator は Task の Scope・Grant・Project の状態を**呼び出しごとに**現在の値から作って渡す（Project の Archive、Task の Scope の変更、Grant の縮小が次の呼び出しから効く）。Broker は渡された Context をそのまま信頼します。`TaskContext.run` は Worker が開始された Task の `attempt` と `retry_count` です（Worker が Retry / Restart で置き換えられた後は、Task の現在の Run と違うので `task_superseded` になります。Worker の新しい Run では、新しい Context を作ってください）。

### 既知の制限と判断

- **承認が広げるのは Level だけです。** 委任できない Capability（`admin.*` など）を持つ Tool は、承認があっても `authz_denied` です（PAW-025 の許可リストのまま。Decision 0004 が PAW-031 に残した点として、この実装は「Approval で委任不可の操作を Agent に許す仕組みは作らない」を選んでいます）。
- 承認できるのは委任元 User だけで、Admin / Owner が他の User の Task を承認する仕組みはありません（取り消しはできます）。
- 外部 write と外部の読み取りの許可は `TaskScope.hosts` と、承認（正確な URL を見て 1 回）で表しています。Issue 作成や PR 作成といった「目的」の単位ではありません。
- 承認者の表示は各引数の 256 文字までです。長い値は全長と Hash の先頭だけが付きます。承認 UI（PAW-022 以降）は `summary` を表示してください。
- **Repository の ACL で判定できない呼び出し。** Path も `repository` 引数もない Tool（`tests.run` のように作業ディレクトリを暗黙に使うもの）は、Project の Resource で判定します。Repository の ACL を効かせたい Tool は、触れる Path か `repository` を必須引数にしてください。作業対象の Repository を `TaskScope.repositories` に正しく並べること（Worktree の Path、ACL）は Orchestrator の責務で、Broker は渡された値を信頼します。
- 引数のない Tool（`host.reboot` など）は承認を開けません（`approval_not_displayable`）。承認が要る Tool は、何をするかを表す引数（対象、理由）を必須にしてください。
- Approval の期限は 1 つです（承認してから使うまでの猶予は別にありません）。期限は Application の時計で比較します（Database の時計ではありません。複数の Host の時計のずれ、Test の時計の注入のため）。
- 却下の Cooldown は Hash 単位で、引数を変えた別の呼び出しは止めません（件数の上限が量を抑えます）。
- `check` と `charge` の間の競合、Symlink の確認と使用の間の競合（TOCTOU）、Credential 検出が Best Effort であることは上に書いたとおりです。
- Model の出力から `ToolCall` を作る Adapter は JSON を `benchmarks/json_input.decode_json` と同じ厳密さ（重複 Key、`NaN` を拒否）で読んでください。Broker は Mapping を受け取り、Key と値の型を上の規則で検査します。
- **後続の課題:** 承認する Process と Agent 側の Process の Role の分離（上）、承認 UI と一覧の Endpoint（PAW-022）、`SECURITY DEFINER` 関数による遷移の限定、Database の時計での期限（Human は Application の時計だけを使う方針で承認した。変える場合は新しい Decision から `Supersedes` する）、`TaskService` への `revoke_on_task_end` の配線と `PostgresTaskActivity` の注入（PAW-034）（[DAG Agent Orchestrator](#dag-agent-orchestrator) の「組み立て」と Project 削除の Sweep が、この配線の形です）、終了時の取り消しに失敗した Task の再取り消し（今は `revoke_task` を呼び直す）、共通 Helper（`paw_backend.db_roles.grant_app_privileges`）による GRANT の置き換え。

## Shared Codex / Claude Connection

[PAW-030](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/26) で実装しました（`paw_backend/connections/`、Migration `0030`）。
Migration `0030` の `down_revision` は `0043` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087 → 0022 → 0083 → 0043 → 0030`。`users`（0021）と `tasks`（0032）が先にある必要があります）。
設計は [要件](../../REQUIREMENTS.md) の「Shared Codex / Claude system connection」「User別Quota」と [SECURITY_RBAC_AUDIT](../../docs/SECURITY_RBAC_AUDIT.md) の External Agent authentication に従い、
要件が決めていない点は **[Decision 0016（Approved。2026-09-26）](../../docs/decisions/0016-shared-connection-adapter-policy.md)** にまとめています。この節の Quota の意味（**未設定は無制限**）・期間（既定の時間帯は **Asia/Tokyo**）・実行中の Task の扱いは、承認された方針です。
**HTTP の Endpoint はありません**（Session は PAW-022 以降）。**Network の呼び出しも Process の起動もしません。** Codex / Claude を実際に呼ぶ Adapter は含みません（実 Adapter の前提だった Provider の規約は、共有 Subscription の利用が問題ないことを Human が確認済みです（2026-09-26）。実 Adapter は別の Issue で、Secret Store と Network の Policy が決まってから作ります）。

Codex と Claude は Workspace 全体で共有する System-level Connection です。User ごとの Connection ではなく、**利用量だけが User と Task に帰属**し、User 別の Quota が適用されます。

```python
service = ConnectionService(
    database,
    authorizer,
    audit_sink,
    adapters,
    secrets,
    budget=budget_tracker,  # 任意。Task の Token Budget（PAW-033）
    lease=QueueLeaseVerifier(queue),  # Queue の Lease（#153）
    period_timezone="Asia/Tokyo",  # 暦の期間の時間帯。省略すると Asia/Tokyo
)
# Owner / Admin。Credential は Handle だけを渡す
await service.connect(admin, ConnectionKind.CODEX, "cred_" + "0" * 32)
# Backend の内部（Scheduler）。確認できれば connected になる
await service.check_health(ConnectionKind.CODEX)
await service.set_quota(
    admin, user_id, ConnectionKind.CODEX, QuotaMetric.REQUESTS, QuotaPeriod.DAY, 100
)
await service.set_quota(
    owner,
    owner_id,
    ConnectionKind.CODEX,
    QuotaMetric.REQUESTS,
    QuotaPeriod.DAY,
    UNLIMITED,
)
# Orchestrator（Backend の内部）が User のために呼ぶ
result = await service.execute(
    principal,
    task_context,
    ConnectionKind.CODEX,
    ConnectionRequest(model="gpt-x", purpose=UsagePurpose.CODING, prompt="..."),
)
```

### 構成

| File | 内容 |
| --- | --- |
| `domain.py` | 閉じた語彙（`ConnectionKind`、`ConnectionStatus`、`UsagePurpose`、`QuotaMetric`、`QuotaPeriod`、`FailureCode`、`RefusalReason`）、`UNLIMITED`、期間の始まりと終わり（純粋関数） |
| `secret.py` | `Secret`（Adapter だけが見る Credential）と `SecretResolver`（Handle から `Secret` を作る Protocol） |
| `adapter.py` | `ConnectionAdapter` Protocol、登録時の検証、`AdapterRegistry`、`AdapterRequest` / `AdapterResult` / `AdapterFailure` |
| `store.py` | SQL（Admission の Transaction、精算、Connection・Quota の変更）。時計は Database のもの |
| `service.py` | `ConnectionService`（認可、Audit、`execute`） |
| `models.py` / `records.py` / `validation.py` / `errors.py` / `limits.py` | ORM、返す値、引数の検証、型付きの Error、上限 |

### Credential

- **平文は、Secret Store の Resolver の内側と、Adapter を呼ぶ 1 回の `Secret` にだけ存在します。** DB の行（`shared_connections.secret_handle`）は Handle（`cred_` + 32 桁の 16 進）だけで、CHECK 制約が平文を拒否します。
  Audit、Log、Error、`repr`、User と Agent への返り値に、平文も Handle も出ません（Owner / Admin の `get_connection` も Handle を返しません）。
- `Secret` は `repr` / `str` / `format` / `bytes` / Pickle / `copy` / `vars` / JSON のどれでも値を出しません（`Secret(<redacted>)`）。値を読めるのは `reveal()` だけで、呼ぶのは Adapter（Backend の Code）です。
  この Package は Secret Store を持たず、平文をどの形でも書きません。Secret Store の製品と保存方式は、要件どおり実装時の選択のままです。
- Adapter の返した文は、返す前に **scrub → 形のわかる Credential の Redact（`tools.credentials.redact_text`）→ scrub → 検査** の順で処理します。`redact_text` は Credential の形を見つけると文の**全体**を正規化する（書式文字の除去と NFKC）ため、全角の `ＡＢＣ１２３` やゼロ幅文字で分けた値が、その処理で**厳密な値そのものに変わりうる**ためです。scrub は値を、正規化・大文字小文字を畳んだ見え方（`fold`）でも探し、元の文の該当する範囲を `[REDACTED]` にします（全角・半角、大文字小文字、ゼロ幅文字、結合文字・ハングルの Jamo の並びを含む）。Redact の後にもう 1 度 scrub し、最後に `Secret.visible_in` で値がどの見え方でも残っていないことを確かめます。残っている答え（`[REDACTED]` の中に値が入る短い値、scrub が追えない文字をまたぐ合成など）は返さず、`invalid_response` の失敗にします（Token 数は数えます）。**追えない形:** 別の文字体系の似た字（キリル文字の `а` など）、空白や改行で区切った値、Encode（base64、逆順、Escape）。
- Adapter や Resolver が投げた例外の文・名前は、記録も Log も返却もしません。Log に出るのは、固定の許可リスト（`log_type_name`）にある例外の型名だけです。
- Connection の Handle を Task の `credential_handles` に入れてはいけません（Orchestrator が TaskScope を作るときの規則）。

### Adapter Interface

```python
class ConnectionAdapter(Protocol):
    kind: ConnectionKind  # ConnectionKind の Member そのもの。文字列 "codex" は不可

    async def check_health(self, secret: Secret) -> ConnectionStatus: ...
    async def run(self, secret: Secret, request: AdapterRequest) -> AdapterResult: ...
```

`AdapterRegistry.register` が登録時に検査します（`ProviderRegistry` と同じ方針）: `kind` の型、2 つの Method が Coroutine 関数で、呼び出しの引数を受けられること。属性の読み取りと検査は Adapter の Code を動かすため、
何を投げても（`BaseException` も）、Task の Cancel を要求しても、Adapter の中身を含まない固定の `AdapterInterfaceError(member)` になります。1 つの種類に Adapter は 1 つで、重複は `DuplicateAdapterError`（置き換えません）。
`AdapterFailure(code)` は Adapter が失敗を分類して報告するための例外です（`FailureCode` の Member だけを持ち、メッセージを持ちません）。Adapter の結果は `type(result) is AdapterResult` と各 Field を Service が再検査し、崩れていれば `invalid_response` の失敗です。

### 状態

`shared_connections`: 種類ごとに最大 1 行（`uq_shared_connections_kind`）。`status` は `connected` / `unavailable` / `expired`、`enabled` は Admin の Switch（別の列。Health Check は再有効化しません）。
作成・Credential の差し替えの直後は `unavailable`（未確認）で、`check_health` が `connected` にします。呼び出しが Provider に Credential を拒否されたとき（`FailureCode.EXPIRED`）は `expired` にします。他の失敗では状態を変えません。
Health Check の結果は、確認した Credential（Handle）がまだ現在のものであるときだけ保存します（差し替え中に終わった古い確認が、新しい Credential を `expired` にしません）。
一般の User には `availability` が種類ごとの `available`（有効・確認済み・Adapter あり）だけを返します（理由は見せません）。

### Health の Probe（Issue #306、[Decision 0100](../../docs/decisions/0100-cli-connection-health-probe.md)）

`connections/probe.py`・`ConnectionService.start_probe`・Migration `0306`（`connection_probes`）と `0325`（`failure_code` に `model_fallback` を足す。Issue #325、[Decision 0102](../../docs/decisions/0102-probe-prompt-wording-and-model-fallback.md) の 3）・`agents/claude_probe.py`・`agents/codex_probe.py`・`api/v1/connections.py`（Route は [Connection の Credential の HTTP API](#connection-の-credential-の-http-apiissue-277)）です。CLI の Connection を、固定の Prompt で Tool のない短い Session（Probe の Adapter の `check_health`）で確かめます。

- **Claude の Probe の Adapter**（`ClaudeProbeAdapter`）: Node の Session と同じ Launcher・Image・Egress（本番は `SystemdLauncher`、`/opt/paw/start-claude`、`127.0.0.1:3128`）で、`--tools ""`・空の MCP の設定（`--strict-mcp-config`）・`--allowedTools` なし・`--max-turns 1`・固定の System Prompt と標準入力（`PROBE_SYSTEM_PROMPT` は `Answer the user's message briefly.`、`PROBE_PROMPT` は `Please reply with the word PAW_PROBE_OK.`。Decision 0102 の 1 の文で、Probe の目的・構成・Tool を告げる語を含まず、Task・User の値を含まない）。`system/init` に Tool も MCP の Server もなく、Model の呼び出しがちょうど 1 回、`result` が成功で、Model の Fallback も Safety Stop もなく、答えが `PAW_PROBE_OK` を含むときだけ `connected`。認証の `api_retry` は `expired`。Model の Fallback（Decision 0102 の 3）は `unavailable` の `model_fallback` です。CLI の通知（`system/model_refusal_fallback`）か `assistant` の `fallback` の block を読んだ時点で CLI を止め、後の行（2 回目の呼び出し・答え・`result`）は読みません。`result` の `safety_stops` が 1 以上のときも `model_fallback` で、`expired` 以外の分類より先にします（先に `expired` で止まった Probe は `expired` のまま。通知のない 2 回の呼び出しは今までどおり `invalid_response`）。それ以外は `unavailable`（Rate Limit は `rate_limited`、形の違いは `invalid_response`、結果のない終わりは `internal_error`）。答えは判定にだけ使い、残しません。`run` は何も起動せず失敗します。
- **Codex の Probe の Adapter**（`CodexProbeAdapter`、Decision 0100 の 10）: `exclusive_sessions` で、Service が Connection の Session の枠（`SessionSlot`）の中で走らせます。枠は期限（120 秒）の前に最大 60 秒待ち、空かなければ `busy`（何も送らず状態を変えない）。枠を取ると Service が Credential とその版を読み、`ProbeSession`（`bind_session`・`still_held`・`write_back`・`cli_running`・`connection_id`）を渡します（枠の外の `check_health(secret)` は何も起動せず `unavailable`）。Adapter は Node の Session（`CodexSessionAdapter`）の起動・版の確認・結び付け・回収をそのまま使います: Login なしの `codex --version`（確かめた版でなければ `invalid_response`、何も送らない）→ 枠の結び付け（0096 の 2 B）→ `probe_config()`（Node の `session_config` から MCP の Server を除いたもの。Server がないので Resource の Tool も出ず、Tool は 1 つもない）→ 確認 → `auth.json` を置く → 確認 → `app-server`（`thread/start` の `baseInstructions` と `turn/start` は Claude と同じ 2 つの文、`environments: []`）。Stream は Probe 用（`CodexStream(probe=True)`: MCP の呼び出しはどれも、実行する Item・Server からの Request も止めて `invalid_response`。答えは最後に完了した `agentMessage` の文で、判定にだけ使う）。Model の呼び出し（`thread/tokenUsage/updated` の `total` の増分）がちょうど 1 回、Turn が `completed`、答えが `PAW_PROBE_OK` を含むときだけ `connected`。`unauthorized`（やり直さない `error` ならその場で止める、または Turn の終わり）は `expired`、`usageLimitExceeded` / `rateLimitExceeded` は `rate_limited`、失敗した Turn・Turn の終わりのない終了は `internal_error`。CLI を止めた後、期限や取り消しの途中でも、枠を確かめてから Login を読み戻し、Refresh されていれば `write_back`（Compare-and-swap、`connection.rotate`）。Session の Directory は Service が枠を返した後（返せたときだけ）消します。結び付けられない・枠が途中で自分のものでなくなった・CLI を止められない Probe は `unavailable`（`ProbeReport.keeps_status`。状態も `checked_at` も変えない）で、止められない CLI は枠を保ち（`connection.session_kept`）Directory を回収の Loop に残します。`model/rerouted`（Provider が別の Model で答えた）は `Codex probe model reroute` の WARNING（Model 名だけ）で、判定は変えません。
- **登録**（`agents/cli_wiring.py` の `build_probe_adapters`）: `[cloud] enabled = true` で `[agents.claude]` があれば、**Ladder が `claude` を名指さなくても**、Orchestrator の `ConnectionService` と HTTP 側の `ConnectionService`（`connections/wiring.py`。このときだけ Resolver が Secret Store）の両方に登録し、どちらも `health_timeout_seconds` は `PROBE_TIMEOUT_SECONDS`（120 秒）。そのため `runtime.toml` は、Orchestrator があり `[cloud] enabled = true` と `[agents.*]` があれば `create_app` の `cli` を渡し（CLI の Runtime は Ladder が名指したものだけ）、起動の検査はそのとき `PAW_SECRET_STORE_DIR` と `session_base = PAW_CLI_SESSION_DIR` を求めます。`[agents.codex]` があれば Codex の Probe も同じく両方に登録し（Launcher は同じ `SystemdLauncher` の `SystemdCodexLauncher`、Credential Store は Secret Store）、Orchestrator 側は Ladder が `codex` を名指さなくても回収の `CodexLoginCollector` を持ちます（HTTP 側は `build_codex_collection` が付ける）。

- `start_probe(principal, kind, trigger)`（`admin.config.manage`）: `trigger` は `attach` / `replace`（Admin の結び付け・差し替えの直後に 1 回）か `manual`（Admin の再確認）。**送る前に** `connection_probes` の `running` の行と `audit_events` の `connection.probe`（`allow`、理由は `trigger`、相関 ID は Probe の ID）を 1 つの Transaction で書き、書けなければ何も送りません。Probe は Process の中の背景の Task で走り、`start_probe` はすぐ `ProbeTicket` を返します（`wait_probe` で待つ。`stop_probes` は Shutdown で取り消し、行を `cancelled` で閉じる）。
- 断る理由（`ProbeRefusedError`、何も書かず何も送らない）: Probe の Adapter がない（`probe_not_configured`）、Connection が無効（`connection_disabled`）、同じ Credential の Probe が走っている（`probe_running`。部分 Unique Index `uq_connection_probes_running` が同時の開始を 1 つにする）、手動の再確認の間隔（`probe_cooldown`。同じ Credential の直前の Probe の終わりから 60 秒、続けて `expired` / `unavailable`（`rate_limited`・`model_fallback` も）のたびに倍、上限 900 秒。`busy` / `cancelled` は数えない。自動の Probe には当てない）。手動の拒否は `connection.probe` の `deny` で Audit し、自動の拒否は Log だけ。Connection がなければ `ConnectionNotFoundError`。
- 結果: `connected` / `expired`（`AdapterFailure(EXPIRED)`）/ `unavailable`（期限 `health_timeout_seconds`・その他の失敗・不正な答え）/ `busy`（Codex の枠が空かない）/ `cancelled`。Adapter は `ConnectionStatus` か `ProbeReport`（結果・失敗の Code・Token・Model・`keeps_status`）を返せます。行には Token と Model と時間（DB の時計）が残り、Prompt・答え・Credential は残りません。**`connection_usage`・Quota・Task の Budget には入りません**（Task にも User にも属さない）。
- 状態に書くのは `connected` / `expired` / `unavailable`（Rate Limit と `model_fallback` と `keeps_status` を除く）だけで、`busy` / `cancelled` / Rate Limit / `model_fallback`（設定の Model がその文を止めただけで、Credential については何も示さない。Decision 0102 の 3）/ `ProbeReport.keeps_status` の `unavailable`（Codex の枠を失った・結び付けられない・CLI を止められない。失敗の Code は `unavailable` / `internal_error` で、同じ Code の他の結果は状態を書くので、Code ではなく報告の印で表す）は状態も `checked_at` も変えません。規則は `changes_status(outcome, failure, keeps_status=...)` の 1 つです（行の `outcome` と `failure_code` にだけ残り、再確認の間隔の数え方では失敗に数える）。書くのは、Connection がまだ確かめた Credential を指し、**Probe の開始の後に別の判定が記録されていない**（`checked_at < started_at`）ときだけです（Probe の途中で Session が `expired` を記録したら、それが残る）。終わりは `connection.probe_result`（System、理由は結果）、状態の変化は今までどおり `connection.status`。
- 落ちた Process が残した `running` の行は、`AbandonedCallReaper` が開始から 10 分で `abandoned` にします（状態は変えない）。
- Actor のない `check_health(kind)` は今までどおり（行を作らない Backend 内部の確認）で、本番で呼ぶ所はありません。

### Quota

1 つの Quota は `(User, Connection の種類, 指標, 期間)` ごとの上限で、数値（0 以上 10^12 以下）か **`UNLIMITED`**（DB では `NULL`）です。**`None` や 0 は Unlimited ではありません。**

| 指標 | 数えるもの |
| --- | --- |
| `requests` | Admission を通った呼び出し（失敗・取り消し・実行中も数える） |
| `tasks` | その期間にその Connection を使った Task の数（同じ Task の複数回は 1） |
| `tokens` | Adapter が返した入力 + 出力（返さない呼び出しは 0。答えを返せない失敗でも、有効な数は数える） |
| `runtime_seconds` | 呼び出しの時間の合計。Database の時計で ms まで測り、秒に切り捨てて比較 |

| 期間 | 範囲 |
| --- | --- |
| `rolling_5h` | 直近 5 時間（終わりの時刻はない） |
| `day` / `week` / `month` | 設定した時間帯（既定 `Asia/Tokyo`。`ConnectionService(period_timezone=)`）の暦の日・週（月曜始まり）・月 |

- 判定は **「使った量 >= 上限」** の 1 つの比較です（上限 0 はすべて拒否）。1 つの指標に複数の期間、複数の指標を同時に設定でき、設定したものだけを、指標・期間の宣言順に判定して、最初に達したものを報告します。
- **設定していない Quota は判定しません（無制限）。** Quota の行が 1 つも無い User、Quota の無い指標・期間、Quota の無い種類は、新しい Task を始められます（Decision 0016 の 2 節。**2026-09-26 に Human が「未設定は無制限」を選びました。** 最初の実装は、Quota が 1 つも無い User の新しい Task を拒否していました（`QuotaNotConfiguredError`）が、この契約に置き換え、その Error と `quota_not_configured` の理由は無くしました）。設定した上限は従来どおり判定し、`UNLIMITED` の明示も有効です。最後の Quota を削除すると、その User はその種類で無制限になります。呼び出しは、無制限でも使用量の行として User と Task に帰属し、Authorizer の `agent.use` の行で記録されます。
- **Quota は、その Connection をまだ使っていない Task の最初の呼び出し（新規の Task）だけを止めます。** すでに使った Task の以降の呼び出しは Quota に達していても通し、記録します（要件の「実行中Taskを原則完了させ、新規Taskのみ停止する」。Task が使う量の上限は Task の Budget）。
  始まった呼び出しは、Quota に達しても止めません（Decision 0016 の 3 節）。
- `requests` と `tasks` は同時の呼び出しでも上限を超えません（下の Admission）。`tokens` と `runtime_seconds` は終わった呼び出しの分だけを数えるので、同時に始まった新規の Task は使った分だけ超えうる。
- `quota_status` が、Quota ごとに現在の期間の使用量、期間の始まりと終わり、`reached` を返します。自分の分は `agent.use`、他の User の分は `admin.usage.view` です。

### Admission（判定と記録を 1 つの Transaction にする）

`ConnectionStore.admit` は `Database.transact_abortable`（期限で Socket を閉じ、Server にも同じ限度を与える）の 1 つの Transaction で次を行います。

1. Task の行を `FOR SHARE`: 存在し、呼び出す User の Task で、終了しておらず、呼び出した Worker の Run（`TaskContext.run`）が現在のものであること（Task の終了・Retry・Restart と Admission が前後に並び、交差しません。Tool Broker の Approval と同じ規則）。
2. Connection の行を `FOR SHARE`: 有効・`connected` であること。Admin の `disable` / `replace_credential` は進行中の Admission を待つので、返った後に新しい呼び出しは始まりません。
3. User と種類の Quota の行を、固定の順序で **`FOR UPDATE`**: この Lock が、同じ User・種類のすべての Admission を直列にします（別の User・別の種類は待ち合いません）。判定に使う値は、Lock を取った**後の**文で読みます（READ COMMITTED では文ごとに Snapshot が新しい）。
4. 時計を Database の `clock_timestamp()` で 1 回読む（Lock の後）。この時刻が、期間の始まりの計算と、追加する行の `started_at` の両方です。
5. 判定（新規の Task の場合）と、`in_flight` の使用量の行の INSERT。

`execute` の全体: 引数の検査、`agent.use`（`Resource.owned_by(context.delegator_id)`: Principal が委任元の User でなければ拒否）、Adapter が登録されていること、Task の Budget（`budget` を渡した場合）、Worker の Queue の Lease（下の「Queue の Lease」）、Admission、Credential の Handle を `Secret` へ解決して Adapter を実行（`request.timeout_seconds` の 1 つの期限が、解決と実行の両方にかかります）、
**精算**（`finally` の中で、専用の Task として実行し、`execute` がその Task を保持して終わるまで待つ: Outcome・Token・Database の時計の経過時間を使用量の行へ書き、Token を Task の Budget へ加算。精算が終わる前に届いた Cancel（遅い間の Cancel、繰り返しの Cancel を含む）は、精算が終わってから伝えます。`asyncio.timeout` の中の `execute` は `TimeoutError` になります。`ToolRunner` の記録と同じ方式）、Credential を取り除いた結果の返却。

- 失敗は `ConnectionCallError(failure)`（`FailureCode`: `rate_limited` / `unavailable` / `expired` / `timeout` / `invalid_response` / `internal_error` / `model_fallback`。`model_fallback` は Health の Probe だけが使う。Migration `0325` が `connection_usage` と `connection_probes` の Check 制約に足した）。記録され、数えられます。呼び出し側の Cancel は `cancelled` として記録し、Cancel を伝えます。
- 始める前の拒否は、使用量の行を書かず、Adapter も Resolver も呼びません: `TaskNotUsableError`（Task が無い・他人の・終了・古い Run・Lease を失った Worker・Lease を読めない。`reason` で区別）、`ConnectionUnavailableError`（未設定・無効・未確認・期限切れ・Adapter 無し。理由は 1 つに揃えます）、`QuotaExceededError`（指標・期間・暦の期間の再開時刻 `resets_at`）、`TaskBudgetError`。
  Database が期限内に答えないときは `ConnectionBusyError`（何も変わっていません。書き込みは COMMIT の前に放棄され、Server も同じ限度で諦めます）。

### Queue の Lease（Issue #153、Decision 0057）

`execute` は、Tool Broker（[Decision 0046](../../docs/decisions/0046-tool-call-lease-fencing.md)）と同じ規則で、**全ての呼び出しで** `context.lease`（Worker の Claim。`QueueLease`）がいま有効かを `ConnectionService(lease=LeaseVerifier)` に尋ねます。本番は Tool Broker と同じ `orchestrator.QueueLeaseVerifier(queue)`（`TaskQueue.holds_lease`: Lock しない 1 つの読み取りで、Lease を延長しない）です。渡さなければ `FailClosedLeaseVerifier` で、全ての呼び出しを拒否します。

- 位置は Task の Budget の後、Admission の前です。単独で拒否できる検査（引数、`agent.use`、Adapter、Budget）は Lease を尋ねずに拒否し、Lease を失った Worker の呼び出しは使用量の行を書かず、Quota も使いません。
- `LOST` は `TaskNotUsableError(RefusalReason.LEASE_LOST)`、`UNKNOWN`・例外・期限（`database_timeout_seconds`）・`LeaseStatus` でない答えは `TaskNotUsableError(RefusalReason.LEASE_UNAVAILABLE)`。どちらも `connection.use` の拒否として Audit に残ります（例外の文言は Log に出さず、型名だけ）。
- 確認は判定の時点の読み取りです。確認を通って実行中の呼び出しは、その間に Lease が切れても止めず、精算（使用量の行、Quota、Task の Budget への Token の加算）は Lease を尋ねずに必ず行います（Provider は Token を消費済みのため）。
- 呼び出し元の反応（`lease_lost` で Run を `LEASE_LOST` として止める。`NodeToolGateway` と同じ）は、Orchestrator の Node からこの Service を呼ぶ経路を作るときに、その経路の側で行います（今は経路がありません）。

### Task の Budget との関係（PAW-033）

`ConnectionService(budget=BudgetTracker)` を渡すと、`execute` は Admission の前に `check(task, planned={TOKENS: 1})`（「もう 1 つ使えるか」）を行い、Token の Budget を使い切った Task、Budget の無い Task を拒否します（Budget が無いことは無制限ではありません）。
呼び出しが Token を返したら `record(task, TOKENS, 入力 + 出力)` で加算します（別の Transaction。失敗は Log に型名だけ残し、呼び出しは失敗にしません）。Quota が止めない実行中の Task が使う量は、この Budget が抑えます。

### 認可と Audit

既存の Capability を使い、新しい Capability は追加していません。

| 操作 | Capability | Resource |
| --- | --- | --- |
| `connect` / `replace_credential` / `enable` / `disable` / `disconnect` / `get_connection` / `list_connections` | `admin.config.manage`（Owner / Admin） | `connection` |
| `set_quota` / `remove_quota` | `admin.quota.manage`。Owner の Quota は Owner だけが変えられる（対象の Role は Store から読み、拒否は `connection.quota.set` / `.remove` の Deny、reason `owner_quota_owner_only`） | `connection_quota`（対象の User） |
| 他の User の `quota_status` / `list_usage` | `admin.usage.view` | `connection_usage` |
| 自分の `quota_status` / `list_usage`、`availability`、`execute` | `agent.use`（`Scope.SELF`。委任不可のまま） | 本人が所有する Resource |
| `check_health` | なし（Backend 内部） | |

`agent.use` は Agent に委任できないので、Agent が自分で Connection を呼ぶことはできません。呼ぶのは Orchestrator（PAW-034）で、`TaskContext` の委任元 User の現在の `Principal` を渡します。

Authorizer の行（Capability 名）に加えて、この Package が ID と Enum だけの Audit Event を書きます: 変更の結果（`connection.connect` / `.replace` / `.enable` / `.disable` / `.disconnect` / `.quota.set` / `.quota.remove`、reason `succeeded`）、状態の変化（`connection.status`、reason は新しい状態、Actor なし）、
呼び出しの拒否（`connection.use`、Deny、reason は `RefusalReason`。`quota_exceeded` など）。許可された呼び出しは、使用量の行と Authorizer の `agent.use` の行で記録します。この Event は変更・拒否の後に書く Best Effort です（書けなくても変更は戻らず、拒否は拒否のまま。失敗は Log に型名だけ）。
拒否は 1 回ごとに 1 行なので、Quota で拒否された呼び出しを繰り返すと Audit が増えます（待たせる側で繰り返さないこと）。

### Database と権限

| Table | 内容 | Application Role への権限 |
| --- | --- | --- |
| `shared_connections` | 種類ごとの Connection（Handle、状態、Switch、最後の確認） | SELECT、INSERT、DELETE、UPDATE(`secret_handle`, `status`, `enabled`, `checked_at`, `updated_at`) |
| `connection_quotas` | User 別の上限（`limit_value` NULL = Unlimited）。`users` に Cascade | SELECT、INSERT、DELETE、UPDATE(`limit_value`, `updated_at`) |
| `connection_usage` | 呼び出し 1 回 = 1 行。`user_id` と `project_id` は履歴（FK なし）、`task_id` は `tasks` へ RESTRICT | SELECT、INSERT、UPDATE(`status`, `failure_code`, `input_tokens`, `output_tokens`, `finished_at`, `duration_ms`) |

使用量の行に、Prompt・応答・Credential・自由な文字列の列はありません（用途は閉じた Category、Model は名前だけの CHECK）。行は削除せず、誰・どの Task・Model・用途・開始時刻は書き換えません。
CHECK 制約が、状態と終了・時間・Token・失敗の種類の対応（実行中は終了も Token もない、失敗のときだけ失敗の種類がある、など）と各上限を DB で守ります。`tests/test_connections_grants.py` が、非 Superuser の Role で Service の Test 群を動かし、権限の集合と禁止される文を確かめます。

### 制限と未確認の点

- **`Asia/Tokyo`（既定）などの名前つきの時間帯は、OS の時間帯 Database（`tzdata`）を使います。** 無い Host では `ConnectionService` の生成時に `InvalidConnectionInputError`（`period_timezone`）になります（`"UTC"` は不要）。
- **PostgreSQL 18 以上が必要です。** Admission と書き込みは `Database.transact_abortable`（`transaction_timeout`。[Decision 0006](../../docs/decisions/0006-tool-broker-policy.md) で承認された要件）を使います。
- **実 Adapter がありません。** 実際の Codex / Claude では動かしていません（Provider の規約は確認済みで、実 Adapter の前提は満たされています）。Adapter の Interface は In-memory の代役でだけ確かめています。
- 実行中の Task は Quota で止まらない（承認済み。Decision 0016 の 3 節）。`tokens` / `runtime_seconds` は終了後に数える。同時実行数、GPU 時間、期限付きの上限の一時緩和は未実装。
- Process が Admission と精算の間で落ちた行は、`in_flight` のまま要求数にだけ数えられます。ただし、開始から `ABANDONED_CALL_AGE_SECONDS`（呼び出しの最長 `MAX_CALL_TIMEOUT_SECONDS` = 1 日に、精算の余裕 1 時間を足した時間。Database の時計で測る）を過ぎた行は、Orchestrator の Lane が動かす Reaper（`paw_backend/orchestrator/connection_reaper.py`、Decision 0016 で承認済み）が `failed` / `internal_error` に精算します。
  - Reaper は `PAW_CONNECTION_REAP_INTERVAL_SECONDS`（既定 600。0 で停止、それ以外は 60〜86,400）ごとに、古い順に最大 1,000 行を 1 つの Statement で精算します（`ConnectionStore.reap_abandoned`。`SKIP LOCKED` を使い、まだ `in_flight` の行だけを変えます）。実行中の行は部分 Index（`status = 'in_flight'`、Migration `0066`）で引きます。各 Cycle の結果（片付けた行、連続の失敗、最後の Error の型）は `AbandonedCallReaper.stats` に残り、[System Health](#system-health--observability) の `connection_reaper` が返します。
  - Decision が決めていない精算の中身は、安全な側を選んでいます。Token は不明のまま（NULL）で、誰にも請求しません（Task の Budget への加算も、実行されなかった精算の一部です）。`finished_at` は Reaper が見つけた時刻です。`duration_ms` は開始からの経過時間ですが、呼び出しの最長時間を上限とします（Deadline がそれより前に呼び出しを終わらせているため。実際には常に上限の値になります）。
  - 精算した行は 1 行ずつ Audit に残します（`connection.usage.abandon`、`system` の Role、使用量の行と Project）。Audit は精算の Commit の後に Best Effort で書きます（失敗は型名だけを Log に残し、精算は取り消しません）。
  - `in_flight` の行を探す Index はありません。表の大きさに比例した走査になりますが、周期が長いので許容しています（Index を足すには Migration が必要です）。
  - 精算より後に届いた本来の精算は、何も変えません（`status = 'in_flight'` が条件のため）。
  精算に失敗した呼び出しは、答えを返し、失敗を Log（型名と使用量の ID）に残します。Task の Budget への加算は精算と別の Transaction です。
- 精算と Budget の加算が終わるまで呼び出し側の Cancel を伝えないため、Database や Budget の Store が止まっていると、Cancel はその分（使用量の行は Database の期限まで。Budget の加算は `BudgetTracker` が中断できない接続を使うため上限なし）遅れます。Event Loop の終了で Task ごと Cancel された精算は防げず、行が `in_flight` のまま残ります。
- Adapter の答えは 1,000,000 文字までです（Credential の Redact の上限 `tools.credentials.MAX_TEXT_CHARS` と同じ）。**返す文の長さで判定します**: Adapter が返した長さ、Credential の値の置き換え（短い Credential は `[REDACTED]` になり長くなる）の後、形のわかる Credential の Redact（`token=abcdef` が `token=[REDACTED]` になるように**長くなりうる**）の後の、どれかが上限を超える答えは、途中で切らずに `invalid_response` の失敗にします（`redact_text` は長い文を切って印を付けるだけなので、黙って短くなった答え、上限を超えて長くなった答えを成功として返さないため）。
- 答えを返せない失敗（`invalid_response`）でも、Adapter が返した Token 数が有効なら、使用量の行・Token の Quota・Task の Budget が数えます（Provider は消費しているため）。入力と出力の Token 数は、答えの本文とも互いにも**別々に**検査し、有効な数は保存し（もう一方が無効でも数える）、有効でない数（負、上限超、bool、非整数）は保存しません（NULL）。どちらかが無効なら、答えは `invalid_response` です。
- Prompt の中身は検査しません（Credential の混入や Privacy の Filter は Orchestrator と Tool Broker の責務）。
- 使用量の保存期間は未定。集計と HTTP の経路は Issue #187（下の節）。専用の Capability（#82）と、Credential の差し替え・削除への Step-up（PAW-023 の後）は、Decision 0016 で承認された後続の Issue です（今は `admin.config.manage` の通常の認可だけ）。
- Health Check を動かす Scheduler と、状態の変化の Owner への通知は Orchestrator / 通知の Issue です。

### 使用状況と Quota の HTTP API（Issue #187、Decision 0069（Approved））

`paw_backend/api/v1/usage.py`。`create_app` が Database のある構成で HTTP 用の `ConnectionService` を作ります（`app.state.connections`。Adapter なし、Secret は解決しない `NoSecretStore`。`connections/wiring.py`）。Database がない構成は 503 です。

| Endpoint | 認可 | 内容 |
| --- | --- | --- |
| `GET /api/v1/usage?scope=self\|workspace&range=last14\|last30\|month` | `self`: `agent.use`、`workspace`: `admin.usage.view` | 合計（Task・Token・前の期間の Task）、日別 × Agent、Agent 別、用途別、Quota、Local の Token、GPU 時間、Escalation した Task。`workspace` は User 別（Task・Token・Quota）も |
| `GET /api/v1/quotas/me` | `agent.use` | 自分の Quota と現在の Window の使用量 |
| `GET /api/v1/users/{id}/quotas` | 自分: `agent.use`、他の User: `admin.usage.view` | 同上。存在しない User は 404（見てよい人にだけ。それ以外は 403） |
| `PUT /api/v1/users/{id}/quotas/{kind}/{metric}/{period}` | `admin.quota.manage` + **Passkey Step-up** | Body `{"limit": 整数 \| "unlimited"}`。Owner の Quota は Owner だけ |
| `DELETE` 同上 | 同上 | 1 つの上限を消す（未設定は無制限）。無ければ 404 |
| `GET /api/v1/admin/users` | `admin.users.manage` | 削除済みでない User（ID・Login 名・Role・状態・作成日時）。`/api/v1/users` そのものは、初回 Setup の URL として推測される Path なので 404 のまま（`tests/test_owner_no_web_path.py`） |

- 集計（`connections/report.py`、`ConnectionStore.usage_report`）は `connection_usage`・`local_usage`・`agent_incidents` を 1 つの Transaction・Database の 1 つの時刻で読みます。「Task」は期間内に Codex / Claude の呼び出しか Local の実行のある Task の数（両方は 1）、「Token」（`tokens.external`）は期間内に始まった呼び出しの入力 + 出力です。期間は Quota と同じ時間帯（既定 `Asia/Tokyo`）の暦日で、`month` の前の期間は前月の同じ日までです。
- Local（Issue #187 の 5、Decision 0077）: `tokens.local` は Local の Runtime が実行中に Task の Budget へ報告した `TOKENS` の合計、`gpu_seconds` は `local_gpu` に置かれた実行が Lease を持った秒数（Budget の `GPU_SECONDS` と同じ切り上げ。CPU への Fallback は数えない）、`daily[].local` と `agents` の `local` は Local の実行のある Task です。用途別は Codex / Claude だけです（Local の実行には用途の Category がない）。`escalations` は期間内に Escalation した Task の数で、Orchestrator の Escalation はすべて Loop 検知からなので `loop_detected` に数え、`failed` は 0 です。User 別の Task・Token は両方の合計です。
- Quota の変更は、Capability → Session の Passkey Step-up（`AuthService.require_passkey_step_up`、変更の直前の別 Transaction）→ Service の認可と Owner の規則、の順に確かめます。Step-up の拒否は `connection.quota.set` / `.remove` の Deny（reason `step_up_required` / `step_up_method_insufficient`）として Audit に残します。
- Test: `tests/test_connections_report.py`（期間と集計、認可）、`tests/test_local_usage_report.py`（Local・GPU 時間・Escalation の集計）、`tests/test_usage_api.py`（HTTP、Step-up、認可の否定）。

### Connection の Credential の HTTP API（Issue #277）

`paw_backend/api/v1/connections.py`。[Decision 0087](../../docs/decisions/0087-cli-secret-store-and-egress.md) の 2（平文は Server の上の管理 Command で Store に入れ、Owner / Admin は Handle を `connect` / `replace_credential` に渡す）の入口です。Web の画面（Design canvas の PAdminConnections）はまだありません。

| Endpoint | 認可 | 内容 |
| --- | --- | --- |
| `GET /api/v1/admin/connections` | `admin.config.manage` | 種類ごと（`codex`・`claude`、未設定も）に、状態（`connected` / `unavailable` / `expired`）・有効・最後の確認・Credential（Store が持つか `stored`、版 `version`）・`revision`・`last_probe`・`probe_available_at`。値も Handle も返さない |
| `POST /api/v1/admin/connections/{kind}` | 同上 + **Passkey Step-up** | Body `{"secret_handle": "cred_..."}`。Connection を作る（201）。既にあれば 409 `connection_exists` |
| `PUT /api/v1/admin/connections/{kind}/credential` | 同上 | Body `{"secret_handle", "expected_revision"}`。`GET` の `revision` の Credential のままのときだけ差し替える（同じ文の条件。違えば 409 `stale_connection_credential`。読み直す） |
| `DELETE /api/v1/admin/connections/{kind}` | 同上 | Connection を消す（使用量の履歴は残る）。参照されなくなった Credential は消える |
| `POST /api/v1/admin/connections/{kind}/health-check` | 同上 | Body なし。Health の Probe を 1 回、背景で始める（202 `{"probe": {"id", "trigger": "manual", "state": "running", "started_at"}}`）。終わりは `GET` の `last_probe` で読む。下の「Health の再確認」 |

- Store がその種類の Credential として持っていない Handle（無い・消えた・別の種類）は 422 `credential_not_stored`。Handle の形でない値は 422 `validation_error`（値は返さない）。Secret Store が設定されていない構成（`PAW_SECRET_STORE_DIR` なし）は、Handle を確かめられないので、結び付けと差し替えを 503 `secret_store_not_configured` で断る（再確認も同じ）。
- `revision` は Connection の ID と Handle の一方向の Digest（Handle は読み戻せない）。差し替えと Connection の作り直しで変わり、Rotation（同じ Credential の Refresh）と Health Check では変わらない。
- Audit: `connection.connect` / `.replace` / `.disconnect` / `.probe`（成功は `succeeded`（`.probe` は `trigger`）、古い `revision` は `.replace` の Deny `stale_connection_credential`、Step-up の拒否は各 Action の Deny `step_up_required` / `step_up_method_insufficient`）。ID と Enum だけで、Handle も値も入れない。
- Step-up: Decision 0016 は Credential の差し替え・削除を PAW-023 の後に Step-up の対象にすると承認している。結び付け（初めての登録）も Credential を扱う変更なので同じにした。
- 結び付けた・差し替えた Connection は、Probe が確かめるまで `unavailable`（Decision 0016）。結び付け・差し替えが Commit した後、Route が Probe を 1 回、背景で始める（`trigger` は `attach` / `replace`。新しい Step-up も間隔の抑えもない。[Decision 0100](../../docs/decisions/0100-cli-connection-health-probe.md) の 6）。応答（201 / 200）は Probe を待たず、Commit した内容から作るので `last_probe` と `probe_available_at` は null。始められなかった Probe（Adapter がない・無効・同じ Credential の Probe が走っている・DB の失敗）は変更を失敗にせず、Log に出るだけで、状態は `unavailable` のまま。
- Test: `tests/test_connections_api.py`（HTTP、権限なし・Step-up なしの拒否、存在しない・別の種類の Handle、CAS、Audit、値と Handle が答え・Audit・Log に出ないこと）、`tests/test_connections_credential_store.py`（Service の状態と CAS）、`tests/test_connections_probe_api.py`（自動の Probe、再確認、`last_probe`、Shutdown）。

#### Health の再確認（Decision 0100 の 7、8）

- 拒否（何も記録せず何も送らない。`connection.probe` の Deny の Audit）: 404 `not_found`（Connection がない）、409 `connection_disabled`（Admin が無効にしている）、409 `probe_not_configured`（その種類の Probe の Adapter がない: `[cloud] enabled = true` と `[agents.claude]`（Codex は `[agents.codex]`）がない配備。Connection の有無より先に見る）、409 `probe_running`（同じ Credential の Probe が走っている）、429 `probe_cooldown`（`Retry-After` の Header に秒）。
- 読み取り: `last_probe` は **いま結び付いている Credential** の最新の Probe（`{"trigger", "state", "outcome", "started_at", "finished_at"}`。`state` は `running` / `finished` / `abandoned`、`outcome` は `running` と `abandoned` の間は null。なければ null）。差し替えの前の Credential の判定は見せない。答えの文・Token・Handle・`failure_code` は出さない。`probe_available_at` は次に再確認できる時刻で、いまできるなら null（間隔は上の「Health の Probe」）。
- Shutdown: Lifespan は Worker を止めた後、DB を閉じる前に `stop_probes` を呼ぶ（CLI を止め、行を `cancelled` で閉じる。状態は変えない）。待つのは `PROBE_SHUTDOWN_WAIT_SECONDS`（20 秒。`PAW_SHUTDOWN_TIMEOUT_SECONDS` の方が長ければそちら）までで、それを超えた Probe の行は Reaper が 10 分で `abandoned` にする。

### Test

`tests/test_connections_*.py`。引数の検証は `test_connections_validation.py`（全 Method × 全引数 × 不正な値の表。Database を使う前に拒否することを、設定されていない Database で確かめる）、
Schema と Migration の上げ下げは `test_connections_schema.py`（Alembic の差分なし、Catalog の一致、制約 1 つずつ）、同時実行は `test_connections_concurrency.py`（実 PostgreSQL、別の Process を模した複数の Service）、
Index の使用は `test_connections_plan.py`、権限は `test_connections_grants.py`。

## Memory / Conversation Schema

[PAW-040](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/34)（Revision `0040`）で実装した Schema です。Version の `status` / `stale_since` の変更履歴は、その後 Revision `0071`（Issue #90）で足しました（下記「Status / Stale の変更履歴」）。
設計は [Memory Architecture](../../docs/MEMORY_ARCHITECTURE.md) と [要件](../../REQUIREMENTS.md) の Memory の節に従います。
Repository / Service は含みません（Shared Memory の管理だけは [PAW-046](#shared-memory-administration) の `memory/shared/` にあります）。

| 層 | Table | 内容 |
| --- | --- | --- |
| Raw Conversation | `conversations`、`messages` | 発言、Tool 結果、Agent 結果、Task の経緯。無期限に保持し、LLM Context へ全文は入れない |
| Session state | `session_states` | Conversation ごとの要約と作業状態（1 Conversation に 1 行） |
| Long-term Memory | `memories`、`memory_versions`、`memory_metadata_changes`、`memory_relations`、`memory_sources`、`embedding_models`、`memory_embeddings` | 確定した知識。Version、Pin / Importance / Status / Stale 状態の変更履歴、関係、出典、Embedding |

3 つの層は別の Table で、Foreign Key でつながるのは出典（`memory_sources`）だけです。
Conversation を消しても Memory と他の出典は残り（`ON DELETE SET NULL`）、Session state と Message は一緒に消えます。
出典の `conversation_id` と `message_id` は組で検証し（複合 Foreign Key）、Message がその Conversation のものでなければ DB が拒否します。
Message だけを消すと `message_id` だけが NULL になり、Conversation の出典は残ります。Message を指す出典は Conversation も指す必要があります。Conversation が NULL の組は複合 Foreign Key の検証（`MATCH SIMPLE`）を通り抜け、Conversation 単位の検索（削除の流れ）から漏れるため、
遅延（`DEFERRABLE INITIALLY DEFERRED`）Constraint Trigger `tr_memory_sources_message_requires_conversation` が拒否します。違反は INSERT ではなく COMMIT（または `SET CONSTRAINTS ... IMMEDIATE`）で分かります。
CHECK 制約にしないのは、Conversation の削除で Foreign Key の `SET NULL` が `conversation_id` と `message_id` を 1 列ずつ NULL にするため、途中で（Conversation が NULL、Message あり）の状態を通り、削除が失敗するからです（順序は Object ID 由来で保証されません）。Trigger は行の最終の状態を読み直して判定します。
読み直しは、Trigger を持つ Table の Schema と名前（`TG_TABLE_SCHEMA`、`TG_TABLE_NAME`）で修飾して行い、関数は `search_path` を `pg_catalog, pg_temp` に固定します。
Application の Role も既定の `TEMP` 権限で一時 Table を作れるため、修飾がないと、空の一時 Table `memory_sources` が読み直しの答えを空にし、不正な行が COMMIT を通ってしまいます（`ShadowedRelationTest`）。
種別 `conversation` の出典が Conversation も Message も指さない行（`conversation_id`、`message_id`、`source_ref` がすべて NULL）は、何の出典かを示さないのに、CHECK 制約を通ります。
Conversation を削除した後に `ON DELETE SET NULL` が残す状態（正当）と区別できないため、CHECK では拒否できません。そこで INSERT だけを見る `BEFORE INSERT` の Trigger `tr_memory_sources_conversation_source_identified` が、新しい行を INSERT の時点で拒否します。
UPDATE には働かないので、Conversation の削除（Foreign Key の `SET NULL`）と、削除の流れが `source_deleted_at` を記録する UPDATE は通ります。既に保存された行は検査しません。

**Scope と ACL。** 各 Version が `scope`（`user` / `project` / `project_group` / `repo` / `shared`）を持ち、Scope に対応する ID を 1 つだけ持ちます
（`owner_user_id` / `project_id` / `project_group_id` / `repo_id`、`shared` は無し）。CHECK 制約が組み合わせを強制します。
`project_group` は、要件の Inferred Preference の例（自由入力「開発系の Project だけ適用」を `scope: project_group` へ構造化）を保存するための Scope です。
要件は Project Group の実体、Member、権限を定義していません。そのため Schema は Group の ID（素の UUID）だけを持ち、
`Principal.project_group_ids`（呼び出し側が決めた、読める Group の ID）に含まれる場合だけ読めます。
Project が Group に属していても、それだけでは Group の Memory は読めません（既定は拒否）。
権限の判定は SQL で行います。`paw_backend.memory.acl` の `readable_memory_versions(principal)` を、
`memory_versions`（と、それを Join する `memory_embeddings`、`memory_sources`、`memory_relations`、`memory_metadata_changes`）を読む全ての Query に付けます。
Vector 検索でも、順位付けの前に付けるため、見えない行が順位に入ることはありません。
`Principal` は User の実効的な権限（読める Project、Project Group、Repo の ID）で、RBAC と Membership から Backend が決めます。
Repo は既定で Project の権限を継承し、Repo 単位の ACL override で外された Repo は `repo_ids` に入れません。
Memory ごとの権限の写しは持ちません（Member の変更で古くなり、漏れの原因になるため）。
Scope 別の Index が `status = 'active'` の絞り込みとあわせて ACL 条件を支えます。
どの Foreign Key にも先頭 Column の Index があり（Conversation や Message の削除が子の Table を全走査しない）、Test が全 Foreign Key を検査します。
Raw Conversation は所有者だけが読めます（`readable_conversations`）。Admin にも本文は見せません。

**Version と履歴。** 編集は新しい `memory_versions` の行です。旧 Version は消さず `status`（`active` / `superseded` / `deprecated` / `history`）を変えます。
1 つの `memories` に `active` は最大 1 行（Partial Unique Index）で、`(memory_id, version_number)` の Unique が楽観ロックを兼ねます。
`memory_relations` が Version の関係（`supersedes`、`extends`、`conflicts_with`、`confirmed_from`、`revalidated_from`、`merged_from`）を新しい側から古い側へ持ちます。
自分自身への関係と、同じ Version を複数の Version が supersede することは DB が拒否します。
Scope を広げる編集は新しい Version で行うため、旧 Version は元の Scope のまま非公開です。
`confirmation_state`（`observed` / `inferred` / `confirmed` / `rejected`）、`freshness_policy`（`permanent` / `revalidate` / `repo_commit` / `expiring` / `session_only`）と、
方針ごとの必須項目（`verified_at`、`revalidate_after`、`commit_sha`、`expires_at`）、`actor`、`change_reason` も Version が持ちます。

**Pin / Importance の変更履歴。** 要件（Manual Memory Editing）は、Pin と Importance を「即反映可能だが、変更履歴は残す」低リスクの Metadata としています。
そのため `memory_versions.pinned` / `importance` は Version の中で更新でき（新しい Version は作りません。本文の編集の楽観ロックと衝突させないためです）、
変更は `memory_metadata_changes` に追記されます（変更前後の `pinned` と `importance`、`actor_type` / `actor_user_id`、時刻）。
記録は `memory_versions` の Trigger（`tr_memory_versions_record_metadata_change`）が行うので、書き込む側が省略することはできません（Table の Owner でない Application は Trigger を止められません）。
Trigger の関数は書き込む側の Session で動き、Application の Role も PostgreSQL 既定の `TEMP` 権限を持つため、同名の一時 Table（や一時 Type `uuid`）で履歴の書き込み先をすり替えられないようにしてあります。
関数は `search_path` を `pg_catalog, pg_temp`（`pg_temp` を明示して最後に置く）へ固定し、履歴 Table は Trigger を持つ Table と同じ Schema（`TG_TABLE_SCHEMA`）で修飾して書き込みます（動的 SQL）。
Test は Application の Role で、一時 Table を先に作ってから Pin を変更し、実際の履歴に行が残ることを確認します（`tests/test_memory_grants.py` の `ShadowedRelationTest`）。
値が変わらない UPDATE は記録しません。`status` と `stale_since` の変更も同じ Trigger が記録します（Revision `0071`。下記「Status / Stale の変更履歴」）。
Trigger は誰の操作か知らないため、書き込む側が同じ Transaction の UPDATE の前に `metadata_change_actor(actor_type, actor_user_id)`（`paw_backend.memory.metadata`）で Actor を示します。
Actor を示さない変更は `memory_metadata_changes.actor_type` の NOT NULL で失敗し、UPDATE も取り消されます。設定は Transaction 内だけ有効（`set_config(..., true)`）で、接続 Pool を通じて次の Request へ残りません。
`memory_metadata_changes` は追記のみ（Application に UPDATE / DELETE は与えません）で、Version と一緒に Cascade で消えます。
限界: Actor の ID は Backend が主張する値で、DB は確認しません（User の Table が無いため。`actor_user_id` と同じ扱い）。Application は INSERT を持つので、変更を伴わない行を追加することはできます（既存の行は書き換えられません）。
`pinned` / `importance` / `status` / `stale_since` は Trigger が使う列なので、型を変える Migration は Trigger を作り直す必要があります。
Permanent / Revalidate など鮮度の設定は Version の不変の列なので、変更は新しい Version になり、その履歴が変更履歴です。

**Status / Stale の変更履歴（Issue #90）。** PAW-040（PR #71）の独立 Review が、`memory_versions.status`（`superseded` / `deprecated` / `history` へ変える）と `stale_since`（Stale の候補として印を付ける・外す）が、以前の値・実行者・時刻を残さずに上書きされる、と指摘しました。
履歴 / Graph が「いつ・誰が Deprecated にした / Stale の印を付けた・外したか」を説明できません。Revision `0071` は、**Pin / Importance と同じ Trigger・同じ追記専用の `memory_metadata_changes`** でこの 2 列も記録します（新しい Table も権限もありません）。
この履歴と、Shared Memory の管理の Audit（[Decision 0009](../../docs/decisions/0009-shared-memory-administration.md) の 12、13 の試みの行と完了の行）は**併存**します。[Decision 0026](../../docs/decisions/0026-memory-status-change-history.md)（承認済み、2026-09-26）が併存を決め、0009 の「削除・復元は Audit にだけ残る」とした記述だけを置き換えています（0009 のそれ以外、Capability 6 つ、完了の行の値と書き方は変わりません）。
Audit は管理操作の試みと完了の記録で、この履歴は Scope を問わずすべての `status` / `stale_since` の変更の記録です。

- **列。** `memory_metadata_changes` に `old_status` / `new_status`（Text）と `old_stale_since` / `new_stale_since`（timestamptz）を足しました。4 列とも NULL 可です。Revision `0040` が書いた行は、Status を持ちません（当時は記録しておらず、後から分かりません）。Trigger が書く行は、常に `old_status` と `new_status` の両方を持ち、Stale 時刻の NULL は「印なし」を意味します。
  CHECK: `status_pair`（Status は両方あるか両方ない）、`status_valid`（既知の Status だけ）、`stale_since_needs_status`（Status のない旧形式の行は Stale 時刻を持たない）、`something_changed`（Pin / Importance / Status / Stale のどれかが変わった行だけ）。
- **Trigger。** `tr_memory_versions_record_metadata_change` は `UPDATE OF pinned, importance, status, stale_since` になり、関数 `paw_record_memory_metadata_change()` は 4 列の変更前後を書きます（`search_path` の固定と、Schema での修飾は Revision `0040` のまま）。1 回の UPDATE で複数の列が変わっても 1 行です。同じ値の書き込み（`status = 'active'` を `active` の Version へ、など）は記録しません。変更の時刻は DB の `clock_timestamp()` で、書き込む側は指定できません。
- **Actor。** Pin / Importance と同じです。書き込む側が同じ Transaction の UPDATE の前に `metadata_change_actor(actor_type, actor_user_id)` で示します。**Actor を示さない `status` / `stale_since` の変更は失敗します**（`actor_type` の NOT NULL。UPDATE も取り消されます）。`system` を黙って記録する案は採りませんでした（Actor を示し忘れた書き込みほど「誰が」を誤って答えるため）。Pin / Importance の既存の規則と揃えています。
  `paw_backend.memory.shared`（`SharedMemoryService`）は、認可した Owner / Admin を `user` の Actor として示してから `superseded`（編集）/ `deprecated`（削除）/ `active`（復元）へ変えます（`tests/test_shared_memory_status_history.py`）。**`memory_versions.status` / `stale_since` を UPDATE する新しいコードは、同じように Actor を示す必要があります**（例: Journal の統合が旧 Version を `superseded` にする処理）。
- **同時実行。** Trigger は行の Lock を取ってから動くので、`OLD` は直前に Commit された更新の結果です。同時の 2 更新は Lock の順に 1 行ずつ記録され（2 行目の変更前は 1 行目の変更後）、同じ値への 2 回目の更新は記録されません。Rollback した更新の行も残りません。
- **Downgrade。** `0040` の関数と Trigger を戻します。旧形式は Pin / Importance の変更を持たない行を保持できないため、**Status / Stale の変更だけを記録した行を削除し、4 つの新しい列を落とします**（Pin と一緒に Status も変えた行は残りますが、Status / Stale の値は失われます）。`0040` が書いた行は変わりません。削除した履歴は、上げ直しても戻りません。
- **限界。** 履歴の Actor は Backend が主張する値です（DB は確認しません。Pin / Importance と同じ）。`status` の遷移の正しさ（`superseded` を `active` に戻さない等）は、これまでどおり Service が守ります。この Trigger は「起きた変更の記録」で、遷移の許可ではありません。
- **Migration の鎖。** Migration `0071` の `down_revision` は `0027` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087 → 0022 → 0083 → 0043 → 0030 → 0027 → 0071`）。Revision ID は Issue 番号で、鎖の順序ではありません。

Test: `tests/test_memory_status_history.py`（Deprecate / Supersede / Stale の印を付ける・外すが、それぞれ 1 行で前後の値と Actor が正しいこと、変更なしの UPDATE は記録なし、Actor なしは拒否、DB の時計、履歴の行の CHECK、同時の遷移と Rollback）、`tests/test_memory_status_history_migration.py`（履歴の行が既にある DB で 0071 を上げる・下げる・上げ直す。旧い行が残ること、Catalog が戻ること）、`tests/test_shared_memory_status_history.py`（Shared Memory の編集・削除・復元）、`tests/test_memory_grants.py`（Application の Role で記録され、新しい列は更新できない）、`tests/test_memory_migration.py`（Model と Migration の差分なし）。

**User / Project / Repo の ID は Foreign Key なし。** `projects`（PAW-026、Revision `0026`）と `users`（PAW-021）の Table は、この Schema の Revision より後にできます（Repo の Table は PAW-027、Revision `0027`）。この Schema からの外部キーは付けていません。
`owner_user_id`、`project_id`、`project_group_id`、`repo_id`、`actor_user_id` は素の UUID Column で、DB は存在を確認しません。
Backend は検証した ID だけを書いてください。Table ができた後の Migration で Foreign Key を追加できます。
Task、Repo 解析、Project Decision の出典も、Table がないため `memory_sources.source_ref` の不透明な文字列です。
種別 `conversation` 以外の出典は、`source_ref` が NULL でなく、1 文字以上であることを CHECK 制約（`ck_memory_sources_other_sources_have_reference`）が求めます。
空文字は NULL ではありませんが、Task、Repo 解析、確認、Decision のどれも指さず、出典として辿れないため拒否します（`char_length(NULL)` は NULL で CHECK を通り抜けるため、NULL も明示して拒否します）。
検査するのは長さだけです。空白だけの文字列は DB が受け入れます。`title`、`content`、`memory_type`、Embedding Model の `id` など、この Schema の他の文字列の Column と同じく、DB は文字列の意味を知らず、
空白の除去や正規化は Backend が行うためです。種別 `conversation` は従来どおり `source_ref` を持てません（`conversation_has_no_opaque_reference`）。Conversation の削除が残す、参照がすべて NULL の状態（正当）はこの CHECK の対象外です。

**Application の Role の権限。** Migration は `PAW_APP_DATABASE_ROLE` の Role に、Table ごとに必要最小限を与えます（[上の規則](#migration-は-application-の-role-に権限を与えるcontributor-向けの規則)）。
未設定のときは何も与えません。TRUNCATE、ALTER、DROP、GRANT は誰にも与えません。

| Table | 与える権限 | 理由 |
| --- | --- | --- |
| `conversations` | SELECT、INSERT、DELETE、UPDATE（`title`、`updated_at` のみ） | 会話の削除は製品の機能。所有者 `owner_user_id`（ACL の境界）と Project / Repo は変更不可 |
| `messages` | SELECT、INSERT | Raw Conversation は追記のみ。履歴を書き換えない。会話ごとの削除は下記の Cascade |
| `session_states` | SELECT、INSERT、UPDATE（`summary`、`state`、`summarized_through_sequence`、`updated_at`） | 要約と状態は会話の進行で更新する。削除は会話と一緒（Cascade） |
| `memories` | SELECT、INSERT、DELETE | 更新する列は無い。DELETE は Memory 全体の削除（会話と関連 Memory の削除、Shared Memory の Admin 削除、User 削除時の Private Memory の消去）で、Version は Cascade で消える |
| `memory_versions` | SELECT、INSERT、UPDATE（`status`、`stale_since`、`pinned`、`importance` のみ） | Version は書き換えない（編集は新しい Version）。本文、Scope と ACL の列、`confirmation_state`、鮮度の設定は変更不可。DELETE は与えず履歴を残す。`pinned` / `importance` / `status` / `stale_since` の UPDATE は Trigger が `memory_metadata_changes` へ記録する（Actor を示さない変更は失敗） |
| `memory_metadata_changes` | SELECT、INSERT | Pin / Importance / Status / Stale の変更履歴は追記のみ（Revision `0071` は列を足しただけで、権限は変えない）。Trigger が Application の権限で INSERT するため INSERT が必要。UPDATE / DELETE は与えない（Version の削除の Cascade でだけ消える） |
| `memory_relations` | SELECT、INSERT | 履歴 Graph の辺は追記のみ |
| `memory_sources` | SELECT、INSERT、UPDATE（`source_deleted_at` のみ） | 出典は追記のみ。会話の削除で失われた出典を記録する列だけ更新できる |
| `embedding_models` | SELECT、INSERT | Benchmark で決めた Model の登録。次元は変えず、Model の廃止は管理者が行う |
| `memory_embeddings` | SELECT、INSERT、DELETE | 再生成できる派生データ。再生成や Model の廃止で削除する。書き換えはしない |

`memories` の DELETE は、要件が書く削除の流れ（Conversation と関連 Memory の削除、Shared Memory の Admin 削除、User 削除時の消去）のために与えています。
物理削除を Application の Role に持たせたくない場合は、削除だけを行う別の保守用 Role（Owner が実行する Job など）へ移す方法もあります。

外部キーの `ON DELETE CASCADE` / `SET NULL` は Table の Owner の権限で実行されます。
そのため Application は、会話を削除すると Message と Session state が消え、出典の参照が NULL になり、
Memory を削除すると Version、関係、出典、Embedding が消えますが、それらの Table への DELETE / UPDATE 権限は持ちません。
Application の Bug や侵害でも、Version の本文や履歴の関係、Raw Conversation を書き換えたり個別に消したりできません。
Version の `status` は列の UPDATE で変わるため、遷移の正しさ（`superseded` を `active` に戻さない等）は Service が守ります。
`downgrade` は Owner の Role が実行し、Table と一緒に権限も消えます。

**pgvector。** Migration が `CREATE EXTENSION IF NOT EXISTS vector` を実行します（Migration の Role に権限が必要。管理者が先に作成済みでもよい）。
`memory_embeddings` は `(memory_version_id, embedding_model_id)` が Key で、`embedding` は **次元を固定しない** `vector` です。
Embedding Model と次元は Benchmark（PAW-019）で決めるため、まだ決めていません。Migration は Model を 1 件も登録しません。
Model の登録は `embedding_models`（Model ID と次元）への通常の INSERT です。
`memory_embeddings` は `(embedding_model_id, dimensions)` でこの Table を参照し、`dimensions` と実際の次元は CHECK で一致させます。
そのため 1 つの Model は 1 つの次元だけを持ち、別の次元の Vector は DB が拒否します。Embedding がある間は、Model の次元の変更も Model の削除もできません。
次元の異なる Vector 同士の距離は計算できないため、近傍検索は先に 1 つの `embedding_model_id` に絞ります（この絞り込みで次元の不一致は起きません）。
ANN Index（HNSW / IVFFlat）はまだありません。PAW-043（[Hybrid Retrieval](#hybrid-retrieval)）は、Model が未定のため追加せず、権限の条件を保つ条件つきで Model の決定後に足す方針を [Decision 0019](../../docs/decisions/0019-hybrid-retrieval-policy.md)（Approved）に書いています。全文検索の Index `ix_memory_versions_search` だけを Revision `0043` が足します。

Model と Migration の一致は Test が検証します（Alembic の autogenerate の差分が空であること、Model から作った Schema と Migration の Catalog（Trigger を含む）が同じであること）。Trigger は Alembic の比較の対象外なので、Model は DDL Event、Migration は同じ DDL の複製で作り、Trigger 関数の定義も Test が比較します。
制約名は `paw_backend.db.Base` の命名規則に従います。

## Shared Memory Administration

[PAW-046](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/40)（Revision `0046`、`paw_backend/memory/shared/`）で実装しました。
Workspace 全体で共有する Memory（Shared Memory）の閲覧・作成・編集・削除・復元と、Shared Memory Candidate の提案・承認・却下、
System Security Policy を優先する Effective View を扱う `SharedMemoryService` です。**HTTP の Endpoint はまだありません**（API の Issue が呼びます）。
要件は [REQUIREMENTS.md](../../REQUIREMENTS.md) の「Shared Memory permissions」、
要件が決めていない選択は [Decision 0009](../../docs/decisions/0009-shared-memory-administration.md)（**Approved、2026-09-25 に Human が承認**）です。

Shared Memory は PAW-040 の Table（`memories` と、`scope = 'shared'` の `memory_versions`）に置きます。新しい Table は Candidate 用の `shared_memory_candidates` 1 つです。
Candidate を Version にしないのは、`shared` の Version は全 User が読める（`memory.acl`）のに対し、Candidate は承認前で、Private な Memory から来た内容を持つためです。

### 権限

すべてのメソッドは、最初の引数に操作する `actor`（`paw_backend.authz.Principal`、または委任元 User と Grant を持つ `AgentActor`）を取り、
`Authorizer` に 1 回問い合わせます。Audit は Authorizer が記録します（`shared_memory.read` は拒否だけ、その他は全件で、記録に失敗すると許可は拒否になります）。
変更が実際に行われたことは、Service が変更と同じ Transaction で完了の行として記録します（下の「変更の完了の記録」）。
Audit の `action` は Capability の値です。Shared Memory を変える操作は、それぞれ**専用の Capability** を使うので、Audit の履歴だけで操作を見分けられます（下の「Audit の Action」）。

| メソッド | Capability | できる人 |
| --- | --- | --- |
| `list_memories`、`get_memory`、`effective_view` | `shared_memory.read` | すべての Active User。`shared_memory.read` を Grant された Agent（全 Project 対象の Grant のみ。Project を限った Grant は拒否） |
| `internal_effective_view` | `shared_memory.read`（`effective_view` と同じ検査） | **Backend 内部（Context の組み立て）だけが呼びます。** User と Agent には出さず、HTTP の Endpoint にも出しません（下の「System Security Policy の優先」）。返す値に Policy の文言を含む唯一の経路です |
| `create_memory` | `shared_memory.create` | Owner、Admin（人間） |
| `edit_memory` | `shared_memory.edit` | Owner、Admin（人間） |
| `delete_memory` | `shared_memory.delete` | Owner、Admin（人間） |
| `restore_memory` | `shared_memory.restore` | Owner、Admin（人間） |
| `approve_candidate` | `shared_memory.candidate.approve` | Owner、Admin（人間） |
| `reject_candidate` | `shared_memory.candidate.reject` | Owner、Admin（人間） |
| `list_candidates`、`get_candidate`、`list_memories` / `get_memory` の `include_deleted=True` | `shared_memory.manage`（管理者だけが見られる情報の閲覧。何も変えない） | Owner、Admin（人間） |
| `propose_candidate` | `memory.use` | User が自分のために。Agent が委任元 User のために（Grant に `memory.use`） |

**自動昇格はしません。** 上の表の管理の操作（`shared_memory.manage` と、操作ごとの `shared_memory.create` などの Capability）は、人間の Owner / Admin の決定だけで行います。

1. Agent（`AgentActor`）と `system` role の Principal（Background Worker）は、Authorizer が何を答えても、常に `AutomaticPromotionRefusedError` で拒否します（Authorizer の判定は先に記録されます）。
   管理の Capability はすべて委任不可（`delegable=False`）でもあります。
2. Owner / Admin 以外の `Principal` は `SharedMemoryPermissionError` です。Authorizer が（Policy の変更などで）許可しても、Service が Owner / Admin でなければ拒否します。
3. Authorizer が `Decision` でない値を返したら拒否します（`invalid_decision`）。
4. Agent は Candidate を提案できますが、Candidate は `pending` のままです。承認は人間だけで、承認した人が Version の `actor_user_id` になります。
   `system` role の Principal（Backend 自身の ID、Background Worker）は Candidate も提案できません（[Decision 0009](../../docs/decisions/0009-shared-memory-administration.md) の 2）。既定の Policy は `memory.use` を与えませんが、Policy の変更などで Authorizer が許可しても、`propose_candidate` は Authorizer の判定を記録した後に `system` role を `SharedMemoryPermissionError`（`reason` は `system_role_may_not_propose`）で拒否します。管理の操作の `AutomaticPromotionRefusedError` とは別のエラーで、Candidate は書かれません（`tests/test_shared_memory_propose_system.py`）。Agent が提案する場合、Service は委任元の Role を持たない（`AgentActor` は委任元の ID と Grant だけ）ため、この検査は `Principal` だけが対象で、委任元が `system` role の場合は Authorizer の Policy の判定（既定は `system` に Capability なし）だけが守りです。
5. Shared Memory を作る・変える経路は、`SharedMemoryService` の上の表のメソッドだけです（`tests/test_shared_memory_contract.py` が公開メソッドの一覧を固定します）。

#### Audit の Action

削除・復元は `memory_versions` の `status` を変えるだけで、Version の行には誰がいつ行ったかの列を足しません（[Decision 0009](../../docs/decisions/0009-shared-memory-administration.md) の 7）。
誰がいつ行ったかは、**2 つの記録が併存**して残します。Audit（この節。管理操作の試みと完了）と、`memory_metadata_changes`（Version の `status` / `stale_since` の状態変化。Revision `0071`）です。
[Decision 0026](../../docs/decisions/0026-memory-status-change-history.md)（承認済み。0009 の「Audit にだけ残る」とした記述だけを置き換える）が、この併存を決めています。
Audit は「誰が管理操作を試み、Commit されたか」、履歴は「この Version の状態がいつ・誰によって何から何へ変わったか」に答えます。同じ削除・復元について 2 つの記録は、対象の Memory、操作した Owner / Admin、遷移が一致します（時刻は Service の時計と DB の時計で別です。共通の Key は持たず、Memory、Actor、時刻で結びます）。`tests/test_shared_memory_status_history.py` が一致を確かめます。
Authorizer は `action` に Capability の値を書くので、全操作が 1 つの Capability（`shared_memory.manage`）だと、削除と復元、作成、編集、承認、却下を見分けられません。
そこで、変更する 6 つの操作にそれぞれ Capability を追加しました（`authz/capabilities.py`。すべて `Scope.SYSTEM`、委任不可、Audit Mode `REQUIRED`、Owner / Admin だけ）。

| `action` | 操作 | `resource_kind`、`resource_id` |
| --- | --- | --- |
| `shared_memory.create` | `create_memory` | `shared_memory`、なし |
| `shared_memory.edit` | `edit_memory` | `shared_memory`、Memory の ID |
| `shared_memory.delete` | `delete_memory` | `shared_memory`、Memory の ID |
| `shared_memory.restore` | `restore_memory` | `shared_memory`、Memory の ID |
| `shared_memory.candidate.approve` | `approve_candidate` | `shared_memory_candidate`、Candidate の ID |
| `shared_memory.candidate.reject` | `reject_candidate` | `shared_memory_candidate`、Candidate の ID |

- Audit の行は `actor_id`（操作した User）、`actor_role`、`decision`、時刻を持つので、「誰がいつ何を試みたか」は行から分かります。拒否された試みも、試みた操作の `action` で残ります。実際に変更が起きたかは、下の完了の行が示します。
- この行は変更の**試み**（判定）です。判定の Audit そのものなので、既存の性質（既定は拒否、Audit の行は変更が見える前に書かれる、Audit を書けなければ許可を拒否に変える）はそのままです。
  変更の前に書かれるので、この行だけでは変更が**起きたか**は分かりません（対象がない、状態が違う、Lock を待ち切れない、更新が失敗する場合も同じ行が残ります）。起きたことは次の完了の行が示します。
- `shared_memory.manage` は、管理者だけが見られる情報の閲覧（削除済みの Memory、Candidate）に残しました。何も変えないので、履歴で見分ける必要が小さく、`resource_kind` と `resource_id` の有無（一覧か 1 件か）で区別できます。
- 限界: 復元・削除の理由（`reason`）は残りません（Audit は Content や自由な文を持たない）。Candidate の承認・却下の理由は Candidate の行にあります。

#### 変更の完了の記録

変更する 6 つの操作は、変更と**同じ Database の Transaction の中**（最後の書き込み）で、`audit_events` へ完了の行を 1 本追加します（`memory/shared/audit.py`、[Decision 0009](../../docs/decisions/0009-shared-memory-administration.md) の 13）。
試みの行と 2 本で 1 回の変更を表し、次の値を持ちます（ID、Enum、固定の `reason` だけです。Memory の内容は含みません）。

| 列 | 試みの行（Authorizer） | 完了の行（Service） |
| --- | --- | --- |
| `action` | 操作の Capability | 同じ |
| `decision`、`reason` | `allow`、`granted_by_system_role` など（拒否は `deny`） | `allow`、`completed` |
| `actor_id`、`actor_role` | 操作した User、Role | 同じ |
| `resource_kind`、`resource_id` | 対象（`create_memory` は ID なし） | 変えたもの。`create_memory` は作った Memory の ID。承認・却下は Candidate の ID |
| `occurred_at` | Authorizer の時計（判定の時刻） | Service の時計（遷移の時刻。新しい Version の `created_at` と同じ読み） |
| `correlation_id` | 呼び出しごとに Service が作った ID | 同じ ID（2 本の行を結ぶ） |

- **完了の行がある ⇔ 変更が Commit された**。Rollback、失敗した Statement、失敗した Commit は行も戻します。完了の行を書けなければ変更も戻ります（fail-closed。Test は行の INSERT と Commit を失敗させて確認）。
- 試みの後で失敗した呼び出し（対象がない、状態が違う、版が古い、Lock を待ち切れない、更新が失敗する）は、**完了のない試み**として残ります（`correlation_id` が同じ完了の行がない `allow` の行）。何も変えなかった呼び出し（内容が同じ編集）にも完了の行はありません。
  拒否された試み、Audit を書けずに拒否された試みは、これまでどおりで、完了しません。
- 「誰がいつ削除・復元したか」は、`resource_id` と `reason = 'completed'` で絞った行の `action`、`actor_id`、`occurred_at` です。同じ変更は `memory_metadata_changes` にも残ります（Version ごとの `status` の前後と、DB の時刻。[Decision 0026](../../docs/decisions/0026-memory-status-change-history.md)）。完了の行の値と書き方は、その Decision でも変わりません。
- 権限は増えません。Application の Role が持つ `audit_events` の INSERT / SELECT（Revision `0025`）で書きます。UPDATE、DELETE、TRUNCATE は Trigger と権限が拒否したままです（`tests/test_shared_memory_grants.py` が確認）。
- 限界:
  - 完了の行は Authorizer の `AuditSink` を通らず、Service が `audit_events` に直接書きます（Sink は別の Transaction で書くため、変更と記録が別れうるからです）。Sink を差し替えた配備では、試みと完了が別の場所に分かれます（現在の Sink は `PostgresAuditSink` だけです）。
  - `decision` の CHECK（`allow` / `deny`）があるため、完了の行も `allow` です。`action` と `decision` だけで数えると 1 回の操作が 2 行になるので、集計は `reason` で分けてください。
  - **失敗そのものの行はありません**。失敗は「完了のない試み」から読みます。失敗の行は Rollback の後に Transaction の外で書くことになり、行がないことが何も証明しないためです。実行中の試みと、Process が落ちた試みも、完了がないので区別できません。
  - `occurred_at` は Service の時計の読みで、Lock を待つ前に読みます。Database が付ける `recorded_at`（Transaction の開始時刻）が、行が確定した時刻に近い値です。
  - Application の Role は `audit_events` に INSERT できるので、Application 自体が偽の行を書けることは、他の Audit の行と同じです（`0025` の限界）。

呼び出しの順序は、(1) 引数の検証（`InvalidSharedMemoryInputError`、`actor` の型を含む）、(2) 認可（拒否は Database に触れる前）、(3) Database の使用、です。
削除済みの Memory を含める読み取りも、認可の前に存在を知らせないため、Owner / Admin 以外には「見つからない」ではなく「権限がない」を返します。

### Shared Memory の状態と Version

Memory は、**現在の Version（`version_number` が最大の Version）** で見ます。現在の Version が `scope = 'shared'` で、`status` が `active`（状態 `ACTIVE`）または
`deprecated`（状態 `DELETED`）のものだけが Shared Memory です。それ以外（他の Scope、`history` / `superseded` の Version）は、この Service では「見つからない」です。

- **作成**: Version 1（`active`、`confirmation_state = 'confirmed'`、`freshness_policy = 'permanent'`、`actor_type = 'user'`）。
- **編集**: 上書きしません。現在の Version を `superseded` にし、新しい Version `n + 1`（`active`）を書き、新しい側から古い側への `supersedes` 関係（`reason` は変わった項目の名前をアルファベット順に `", "` でつないだもの）を追加します。
  `expected_version` が現在の番号と違えば `SharedMemoryVersionConflictError`（Optimistic Lock）。何も変わらない編集は、何も書かずに現在の Memory を返します。削除済みの Memory は編集できません（先に復元）。
- **削除**: 現在の Version の `status` を `deprecated` にします（何も消しません）。**復元**は `active` に戻します。Version は増えません。誰がいつ削除・復元したかは、Audit の試みの行と完了の行に残ります（上の「変更の完了の記録」）。Revision `0071` 以降は、`memory_metadata_changes` にも残ります（変更前後の `status`、実行した Owner / Admin、DB の時刻。編集で旧 Version を `superseded` にする変更も同じです。Audit の行と併存する記録で、[Decision 0026](../../docs/decisions/0026-memory-status-change-history.md) が決めています）。Service は認可した Owner / Admin を `metadata_change_actor` で `user` の Actor として示してから `status` を更新します（示さない更新は DB が拒否します。`tests/test_shared_memory_status_history.py`）。
  削除済みの Memory は、一般 User の一覧・取得には出ません（「見つからない」）。
- 編集できる項目は `title`（200 文字まで）、`content`（20,000 文字まで）、`memory_type`（`[a-z][a-z0-9_]{0,63}`）、`importance`（0〜100）、`policy_subjects`（20 個まで）です。`reason`（500 文字まで）は Version の `change_reason` になります。
- 一覧は古い順（`memories.created_at`、同時刻は `id`）で、`limit`（1〜200、既定 50）と `offset`（0〜100000）で区切ります。

### Candidate

Candidate は「Shared Memory にしたい内容」で、提案者（User、Agent の場合は委任元 User と Agent）、元の Memory の Scope と任意の Version ID（提案者の申告で、Service は確認しません）、状態を持ちます。
**Owner / Admin だけが見られます**（`list_candidates`、`get_candidate`）。

- 状態機械は `pending` → `approved` / `rejected` だけです（`lifecycle.next_candidate_state`）。決定済みの Candidate への操作は `SharedMemoryStateError` です。
- **承認**は、1 つの Transaction で、Candidate を `FOR UPDATE` でロックし、Candidate の内容で新しい Memory の Version 1 を書き、`memory_sources` に
  `source_type = 'user_confirmation'`、`source_ref = 'shared_memory_candidate:<candidate id>'` の 1 行を書き、Candidate を `approved`（決定者、時刻、任意の理由、新しい Memory の ID）にします。
- **却下**は Candidate を `rejected` にするだけです。
- 1 人が持てる `pending` の Candidate は 50 件までです（`CandidateLimitError`）。Agent の提案は委任元 User に数えます。数える処理は User ごとの Advisory Lock で直列化するので、同時に提案しても超えません。

### System Security Policy の優先（Effective View）

Shared Memory は System Security Policy を上書きできません。Backend は文章の矛盾を判定できないので、衝突は**宣言**で決めます。

- Shared Memory は `policy_subjects`（`merge.permission` のような、`.` 区切りで最大 5 階層の Key）を持てます。Owner / Admin が作成・編集・承認のときに設定します。
- Policy の項目 `SystemPolicyItem` は `policy_id`、`subject`、`statement`（不透明な本文）です。項目は `SystemPolicySource.items()` から、呼び出しごとに読みます（`StaticPolicySource` は固定のリスト用）。Policy の内容はこの Issue では決めません。
- Memory の `policy_subjects` のどれかが Policy の `subject` と等しい、またはその下位なら、その Memory は上書きされます（`merge` は `merge` と `merge.permission` を覆い、`mergeable` や `merge_x` は覆いません。Policy が下位のときも覆いません）。
- `effective_view` は、上書きされた Memory を `memories` に含めず、`overridden` に ID と勝った Policy の ID だけを返します（内容は返しません）。
  **Policy の文言（`statement`）は、User にも Agent にも返しません。** 返す `EffectiveSharedMemory` には `applied_policies` の欄がなく、`repr` や `dataclasses.asdict` にも文言は現れません（[Decision 0009](../../docs/decisions/0009-shared-memory-administration.md) の 10）。
- 上書きした Policy の項目（文言を含む。`policy_id` 順）は、**Backend 内部の Context の組み立て**だけが `internal_effective_view` で受け取ります（`InternalEffectiveView.applied_policies`）。
  引数で切り替える方式ではなく別のメソッドにしたのは、`effective_view` のどの引数でも文言を出せないようにするためです。`repr` には `applied_policies` を含めません（Log に出さないため）。
  API の Issue が Service を HTTP に出すときは、`effective_view` だけを出します（`internal_effective_view` を出さないことを、その Issue の Review で確認します）。
- Policy を読めないとき（Source の失敗、遅延、契約違反）は、Memory を 1 件も返さずに `PolicySourceError` で失敗します（fail closed）。エラーと Log に Source の例外の文言は出ません。
- `list_memories` と `get_memory` は保存されている Memory をそのまま返します（管理用）。モデルに渡す内容は、Backend 内部では `internal_effective_view`、User に見せる画面や API では `effective_view` で作ります。
- **限界**: `policy_subjects` を宣言していない Memory は、この規則では上書きされません（意味の矛盾は Owner / Admin の承認と、PAW-042 の矛盾検出で補います）。Shared Memory は権限を与えないので、Tool や Merge の可否は Memory と無関係に Backend が強制します。

### Database と権限

Migration `0046` は `shared_memory_candidates` を作ります（`down_revision` は `0050`）。
Application の Role には、[上の規則](#migration-は-application-の-role-に権限を与えるcontributor-向けの規則)のとおり、Service が実行する最小の権限だけを与えます。

| Table | 与える権限 | 理由 |
| --- | --- | --- |
| `shared_memory_candidates` | SELECT、INSERT、UPDATE（`state`、`decided_by`、`decided_at`、`decision_reason`、`memory_id` のみ） | 提案（INSERT）と 1 回の決定（UPDATE）。`SELECT ... FOR UPDATE` は UPDATE 権限が要り、この 5 列で足りる。提案の内容、提案者、出典、作成時刻は書き換えられず、DELETE も与えない |
| `memories`、`memory_versions`、`memory_relations`、`memory_sources` | PAW-040 のまま | Service は INSERT と、`memory_versions.status` の UPDATE だけを使う。`memories` の DELETE は使わない（削除は `deprecated`。物理削除の経路は別 Issue） |
| `audit_events` | Revision `0025` のまま（SELECT、INSERT） | Authorizer の試みの行と、変更ごとの完了の行（変更と同じ Transaction の INSERT 1 本）。UPDATE、DELETE、TRUNCATE は与えず、Trigger も拒否する |

`shared_memory_candidates` の CHECK 制約は、状態の値、文字数の上限（Service の上限と同じ数）、`pending` は決定を持たないこと、決定済みは決定者と時刻を持つこと、`memory_id` は `approved` だけが持つことを強制します。
`memory_id`、人・Agent・出典の ID は、外部キーのない素の UUID です（PAW-040 の Test が、Memory の層の Table と他の Table を外部キーでつなぐことを禁じています）。DB は存在を確認せず、Service は承認で自分が書いた Memory の ID だけを入れます。

`tests/test_shared_memory_grants.py` は、Service の Test を非 Superuser の Role で実行し、権限が過不足ないことを検査します。

### 同時実行

- 1 つの Memory に書く操作（編集・削除・復元）は、まず `memory_lock_key(memory_id)` の Advisory Lock（Transaction 単位）を取り、新しい Statement で現在の Version を読みます。
  そのため同時に編集する 5 人のうち、勝つのは 1 人で、残りは `SharedMemoryVersionConflictError` です。削除と編集が競合しても、`active` の Version が残ることはありません。
- Candidate の決定は Candidate の行を `FOR UPDATE` でロックし、`WHERE state = 'pending'` の条件付き UPDATE で決めるので、同時に 2 回承認しても Memory は 1 つだけです。
- 書き込みの Transaction は `SET LOCAL lock_timeout`（`lock_timeout_ms`、既定 3000）で始まり、超えると `SharedMemoryBusyError`（何も変わらない）です。読み取りはロックを待ちません。
- `version_number` の Unique 制約と `active` の Partial Unique Index が、最後の防波堤です。

### Rule 関数と Service の分担

判断の規則（Candidate の状態機械、Version の扱い、優先の解決）は、純粋な関数として `lifecycle.py` と `precedence.py` に分けています。
Service（`service.py`）は認可、検証、Transaction、Lock、SQL を持ち、判断の箇所でこれらの関数を呼びます。
Service は、Rule 関数の戻り値を、契約に照らして確認してから書き込みます（`RulesContractError`）。
たとえば、承認では Candidate と違う内容の Draft や期待と違う状態を、編集では並び順の違う変更項目や、版の違う Plan を拒否し、状態の更新は「更新前の状態が想定どおり」の場合だけ行います。

| Module | 関数 |
| --- | --- |
| `lifecycle.py` | `next_candidate_state`、`check_deletable`、`check_restorable`、`apply_changes`、`changed_fields`、`plan_edit`、`draft_from_candidate` |
| `precedence.py` | `subject_covers`、`overriding_policy_ids`、`resolve_effective_view` |

**実装の由来:** この 2 つの Module の関数本体（10 個）は、ローカルの Qwen3-Coder-30B-A3B が、契約（Docstring と手計算した例）と Test だけを仕様として実装しました（1 回の実行、約 190 回の Tool 呼び出し）。Claude が書いた契約と Test（507 件）を、実 PostgreSQL の全体の CI（2,885 件）で通ることを確認しました。
Review で、`resolve_effective_view` の仕様の Docstring が Model によって書き換えられていたため、元の Docstring に戻しています（本体の振る舞いは変えていません）。空の作業 File（`APPROVED`、`REJECTED`）も残していたので削除しました。
Model の実装は、Test を通すことに必要な範囲で素直な書き方です。Model が書いた部分と、Claude が書いた部分（Model、Service、Validation、Migration、Test、Decision 0009）の境界は、上の表のとおりです。

### 制限と未確認の点

- HTTP の Endpoint、通知、Web の画面はありません。提案者が自分の Candidate の状態を見る方法もありません（Decision 0009 の 3）。
- Policy の実体（保存、Admin による変更、強制）はこの Issue の範囲外です。`SystemPolicySource` の実装は、Policy を持つ Issue が用意します。
- `policy_subjects` の宣言が前提です（上の限界）。PAW-042 の矛盾検出が宣言を補う設計は未実装です。
- Shared Memory の鮮度（再確認の期限など）は `permanent` 固定です（PAW-042 で決めます）。
- Embedding と Markdown Projection（PAW-045）は、この Service を通りません。Shared Memory を読む Retrieval は、`readable_memory_versions` を使い、モデルに渡す前に Policy の優先を適用する必要があります（この Service の `internal_effective_view`、または `precedence.resolve_effective_view`。どちらも Policy の文言を含む `InternalEffectiveView` を返すので、User や Agent へ返すときは `.public()` か `effective_view` を使います）。PAW-043 の `HybridRetriever`（[Hybrid Retrieval](#hybrid-retrieval)）は、`shared` の候補があるときに `SystemPolicySource` を読み、`precedence.overriding_policy_ids` で Policy が覆う Memory を返しません（文言は使いません）。
- 上限の数値（50 件、20 個、20,000 文字など）は実測に基づかない仮の値で、`memory.shared.limits` にあります。
- Migration `0046` の `down_revision` は `0050` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046`）。Revision ID は Issue 番号で、鎖の順序ではありません。統合時に Orchestrator が並びを確認します。
- 一覧の同時刻の並び（`id` の副次キー）は決定的にするためのもので、Test は「同時刻の 12 件が `id` 順」だけを確認します。Query Plan によっては副次キーがなくても同じ順になるため、その Test だけでは副次キーの削除を検出できません（変異 Test で確認済み）。

### 承認された判断

[Decision 0009](../../docs/decisions/0009-shared-memory-administration.md)（Approved、2026-09-25 に Human が承認）の次の点は、承認された方針です。

1. Candidate を別 Table にすること、Agent の提案を許すこと、提案者に Candidate を見せない（結果を返す仕組みは今は作らない）こと、`pending` 50 件の上限（暫定値として承認）。
2. 削除・復元を `status` の切り替えにし、Version を増やさないこと（誰が削除したかは Audit Event だけ）。その Audit の `action` を操作ごとに分けるために Capability を 6 つ追加したこと（閲覧は `shared_memory.manage` のまま。Decision 0009 の 12）と、変更の完了を Audit の行として同じ Transaction で書くこと（同 13。Service が `audit_events` に直接書く）。
3. `policy_subjects` の宣言で Policy との衝突を決めること（宣言がなければ上書きされない。この限界を受け入れた）。
4. `effective_view` は、上書きした Policy の `statement`（文言）を User にも Agent にも返さないこと。文言は Backend 内部の `internal_effective_view` だけが受け取ります（Global System Prompt との関係は、公開する場合に別途決める。Decision 0009 の 10）。
5. 承認した Shared Memory の鮮度を `permanent` にすること（PAW-042 で見直す）。

### Test

`tests/test_shared_memory_*.py`。Rule 関数は Database なしの Test（`..._rules_*.py`）、Service は実 PostgreSQL の Test（`PAW_TEST_DATABASE_URL` がないと Skip）、
Migration（上げ下げ、Model との差分、制約）、権限（非 Superuser の Role で Service の Test を実行）、自動昇格の拒否（`..._promotion_refused.py`）、
操作ごとの Audit の `action`（`..._audit_actions.py`。実 `audit_events` の行を読み、非 Superuser の Role でも実行）、
変更の完了の記録（`..._completion.py`。成功は完了の行が続くこと、失敗・Lock の待ち切れ・更新の失敗・Commit の失敗は完了の行がなく変更もないこと、完了の行を書けなければ変更も戻ること。非 Superuser の Role でも実行）があります。

## Immediate Journal / Background Consolidation

[PAW-041](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/35)（Revision `0041`、`paw_backend/memory/journal/`）で実装しました。
User Message を受けたら Raw Conversation と Pending Observation を**同じ Transaction で即時に保存**し（`MemoryJournal`）、
Memory の整理は**背景の Queue**（`ConsolidationQueue`）から Worker（`Consolidator` と `MemoryWorker`）が行います。
**HTTP の Endpoint も、Worker の Process もまだありません**（Chat の層が `MemoryJournal` を呼び、Worker の Process が `Consolidator.run_batch` を定期的に呼びます）。
要件は [REQUIREMENTS.md](../../REQUIREMENTS.md) の「Immediate Journal / Background Consolidation」と [Memory Architecture](../../docs/MEMORY_ARCHITECTURE.md) の 18 節、
要件が決めていない選択（Scope と State の扱い、優先度の割り当て、Queue の数値、保持、高リスクの領域）は
[Decision 0018](../../docs/decisions/0018-memory-journal-consolidation-policy.md)（**Approved、2026-09-26 に Human が承認**。8 点すべて推奨どおり）です。
数値と高リスクの語彙は、実測に基づかない**暫定値として承認**されています（下の「承認された判断」）。

```text
User Message
   |  MemoryJournal.record_user_message        （1 Transaction。GPU も Model も使わない）
   v
messages（Raw）  +  memory_journal_entries（state = pending: Pending Observation）  +  memory_consolidation_queue（Job）
   |
   |  Assistant の応答 ......... 次の Turn は pending_observations を読む（未整理でも直前の指示を失わない）
   v
Consolidator.run_once / run_batch                       （背景。GPU が止まっていれば Job は待つ）
   1. claim_next    ... Lease（claim_count が Fencing Token）
   2. worker.extract(本文)  ... 検証は書き込みの前に出力全体を
   3. 1 Transaction ... Lease の確認 -> Candidate の Version -> Entry を consolidated -> Job を completed
```

### Table

| Table | 内容 |
| --- | --- |
| `memory_journal_entries` | User Message 1 件につき 1 行。会話・Message・Turn・`event_sequence`・Owner・Project / Repo・記録時刻（書き換えない）と、処理状態（`state`、`consolidated_at`、`outcome`）。`state = 'pending'` の行が Pending Observation。本文は複製せず `messages` を指す（複合 Foreign Key、`ON DELETE CASCADE`: Conversation を消すと Entry も Job も消える） |
| `memory_consolidation_queue` | Job。優先度、Lease（`claim_count` が Fencing Token）、再試行（`attempts`、`deferrals`、`available_at`）、Dead Letter（`status = 'dead'`）。1 つの Entry に有効な Job は 1 つ（Partial Unique Index） |
| `memory_consolidation_keys` | Worker の `key`（Owner ごと）が指す Memory と、その現在の Version を作った Entry の順序の印（古い Turn が新しい Memory を上書きしないための Guard）。Memory と一緒に消える |

3 つとも PAW-040 の Memory の層に属し、Foreign Key は Memory の層の内側だけです（`tests/test_memory_schema.py` の許される辺に、この 3 本を足しました）。
User / Project の ID は、他の Memory Table と同じく素の UUID です。

### Journal（同期の半分）

`MemoryJournal(database, authorizer)` の 4 つのメソッドです。すべての引数を最初に検証し（Authorizer にも Database にも触れる前）、次に `memory.use` を Authorizer に問い、最後に Database を使います。

| メソッド | 動作 |
| --- | --- |
| `record_user_message(actor, conversation_id, content, *, turn_id=None, priority=NORMAL)` | **Raw の Message、Entry（`pending`）、Job を 1 Transaction で保存**する（どれかが失敗すれば全部戻る）。`JournalReceipt`（ID と `event_sequence`）を返す。人間の `Principal` だけ（Agent は `InvalidJournalInputError`） |
| `append_message(actor, conversation_id, role, content, *, turn_id)` | Assistant / Tool / Agent / Task の Message を、同じ Sequence で保存する（Raw だけ。Observation も Job もない）。`role` に `user` は不可 |
| `pending_observations(actor, conversation_id, *, limit=50)` | 整理が済んでいない Observation を返す（次の Turn が読む）。Dead Letter の Job の Observation も含む。**`limit` を超えて溜まっているときは、最新の `limit` 件を選び、古い順（`event_sequence` 順）に並べて返す**（長い GPU 停止のあとでも、直近の指示が外れない）。古い分は `pending` のままで、Queue が通常どおり整理する。Cursor はないので、全件が要る呼び出し側は `sync_status` の件数を見る |
| `sync_status(actor, conversation_id)` | UI の 4 つの状態の件数: 整理中（`consolidating`）、Worker 待ち（`waiting_for_worker`。GPU に届かなかった）、再試行（`retrying`）、失敗（`failed`。Dead Letter）。全部 0 なら同期済み |

- **Event Sequence。** Conversation の行を `FOR NO KEY UPDATE` で Lock し、その会話の Message の最大値 + 1 を割り当てます（0 から）。同じ会話への書き込みはこの Lock で 1 つずつになるので、番号は重複せず、欠番がなく、Commit の順に並びます。Conversation を削除中の書き込みは Lock を待ち、Commit 後に「見つからない」になります。`(conversation_id, event_sequence)` の Unique（`messages`）が最後の防波堤で、会話の Message は Journal を通してだけ追加する必要があります（自分で番号を選ぶ書き込みは衝突します）。
- **優先度は呼び出し側が決めます**（HIGH: 明示的な Preference / Decision、NORMAL: 既定、LOW: 再処理）。Journal は本文を読んで判断しません。
- **権限。** `memory.use`（`Scope.SELF`）だけを使います。**新しい Capability は追加していません**。自分の Conversation だけを扱え、他の User（Admin を含む）の Conversation は、存在しない Conversation と同じ `ConversationNotFoundError` です。`AgentActor` は、委任元の Grant に `memory.use` があれば `append_message`、`pending_observations`、`sync_status` を呼べます。
- **Lock。** 書き込みの Transaction は `SET LOCAL lock_timeout`（`lock_timeout_ms`、既定 3000）で始まり、待ち切れなければ何も保存せず `JournalBusyError` です。それ以外の Database のエラー（制約違反、権限、接続の失敗など）は、何も保存せず `JournalDatabaseError` です。**SQLAlchemy / psycopg のエラーは渡しません**: その文言には Bind した値（Message の `content`。個人的な内容や Credential のことがある）が入り、PostgreSQL の `DETAIL` は失敗した行を引用するためです。`JournalDatabaseError` の文言は固定で、持つのは閉じた `sqlstate`（`23514` など）だけです。`__cause__` も `__context__` も元のエラーを指さない（`raise ... from None` だけでは `__context__` が残るため、Raise の後で外す）ので、Traceback・Log・`repr` のどこからも元のエラーに届きません（`paw_backend/memory/journal/sql.py`、`tests/test_journal_failures.py` の `DatabaseErrorPrivacyTest`。この Test は `hide_parameters` なしの Engine で、Journal の変換だけで漏れないことを確かめます）。

### Queue（背景）

`ConsolidationQueue(database, *, lease_seconds=300, max_attempts=5, backoff=Backoff(), lock_timeout_ms=3000)`。Task Queue（PAW-033、[Decision 0007](../../docs/decisions/0007-task-queue-budget-and-loop-policy.md)）と同じ作りで、Database が唯一の Source of Truth、時刻は Database の `clock_timestamp()` だけです（時刻を渡す口はありません。Test は Database 側の行を動かします）。

- **優先度。** `priority_rank`（HIGH 0、NORMAL 1、LOW 2）、`enqueued_at`、`id` の順に Claim します。再試行した Job も元の位置に戻ります。Aging はなく、HIGH は実行中の Job を中断しません。
- **Claim。** `FOR UPDATE SKIP LOCKED` で 1 件を選び、Lease を与えます。他の Claimer が Lock している行は待たずに飛ばします。`queued` で `available_at` を過ぎたもの、または Lease が切れた `claimed` が対象です。
- **Lease と Fencing。** Claim のたびに `claim_count` が 1 増え、`heartbeat` / `fail` / `dead_letter`（と Consolidator の完了）は、この世代を**必須の引数**として受け取ります。Lease が切れて別の Worker（同じ Worker ID でも）が Claim し直した Job に、古い世代は何もできません（`LeaseLostError`）。Lease は Row Lock を取った**後**の Statement で、Database の時計で判定します。
- **再試行と Dead Letter。** `fail` は Job を遅延つきで `queued` に戻すか、`dead` にします。遅延は `30 秒 × 2^(n-1)`、上限 900 秒（`Backoff`）。数える失敗（Timeout、Worker の例外、出力の契約違反、書き込みの失敗）は `attempts` を増やし、5 回目で `dead` です。**Worker が使えない（GPU 停止）は数えません**（`deferrals` だけが増え、遅延は伸びますが Dead Letter にならず、復帰後に再開します）。Lease が切れた Job の再 Claim は、失敗 1 回として数えます（Worker を落とし続ける Job が無限に続かない）。
- **Dead Letter は Observation を消しません**（Entry は `pending` のまま、`pending_observations` に出ます）。`enqueue(entry_id, priority)` が新しい Job を作ります（冪等: 有効な Job がある Entry には、その Job を返します）。
- **Index。** Claim の Index と一意性の Index は Partial（`WHERE status IN ('queued', 'claimed')`）で、完了・Dead の Job を残しても使えるよう、Status を SQL の文面に書き込みます（`tests/test_journal_queue.py` が Generic Plan で確認）。

### Consolidator と Memory Worker

`Consolidator(database, queue, worker, *, worker_id, worker_timeout_seconds=120, batch_size=10)`。`run_once()` は 1 Job を最後まで進め、`run_batch()` は `batch_size` 回まで繰り返します（Job がなくなるか、Worker が使えなかった時点で止まるので、止まった GPU に Job ごとには問い合わせません）。

- **`MemoryWorker`**（Protocol）は Memory Worker Benchmark（PAW-018）が評価する契約です。`async def extract(input_text: str) -> str` が `memory-worker-output-v1`（`key`、`scope`、`state`、`supersedes`、任意の `content` と `conflicts_with`）の JSON 文字列を返します。GPU に届かないときは `WorkerUnavailableError`（または `ConnectionError`）を送出します。**Model は入力の本文しか受け取りません**（User ID も他の User の Memory も渡りません）。`tests/test_journal_worker_contract.py` が Schema File と比べ、`jsonschema` がある環境では同じ文書を両方の Validator に通します。
- **出力は書き込みの前に全体を検証します**（`parse_worker_output`）。Schema の規則に、Backend の上限（20 件、`key` 200 文字で制御文字なし、`content` 8,000 文字、`conflicts_with` 10 件、出力 400,000 文字）と、重複した Member 名・`NaN`・深い入れ子の拒否を足しています。**1 つでも違反すれば出力全体を捨てます**（Benchmark の `schema_adherence` と同じ）。エラーは閉じた Code だけで、出力の文言を含みません。
- **Worker の主張は主張です**（`rules.py`、[Decision 0018](../../docs/decisions/0018-memory-journal-consolidation-policy.md)）。

| Worker の出力 | Backend が書くもの |
| --- | --- |
| `scope` が `user` / `project` / `repo` | どれも **`user` Scope（会話の Owner だけが読める）**。Owner は DB の Conversation から取る。`project` / `repo` は `attributes.recommended_scope` に残すだけで、範囲を広げるのは確認 Flow（PAW-044）の新しい Version |
| `scope` が `shared` | 書かない（`refused_shared`）。Shared Memory へ自動で昇格しない |
| `state` が `inferred` | `inferred` |
| `state` が `confirmed` | **`observed`**（Confirmed は User の確認だけ。元の主張は `attributes.worker_state`） |
| key または内容が高リスクの領域（Merge、Delete、公開、ACL・Role・権限、Credential・Secret、外部送信） | Memory にせず、Outcome に候補を保存して保留（`held_high_risk`）。語彙は暫定の一覧で、補助の網。どの状態の Memory も権限や実行を与えない |
| 既存の **Confirmed** の Memory と内容が違う | 書かない（`held_confirmed`）。同じ内容なら重複（`duplicate`） |
| User が**範囲を広げた** Memory（`project` / `repo` の新しい Version。確認 Flow が作る） | 書かない・退役させない（`held_widened`。同じ内容なら `duplicate`）。Worker は、User が決めた範囲を変えない。key で Memory を探すときは、Owner の `user` Scope の Version を 1 つ持つ Memory を、最新の Version（広げた Version）まで含めて読む（広げた Version には Owner の列がないため。他人の Memory を指す Registry の行は、何も読まずに失敗する） |
| User が却下・無効化した Memory | 書かない（`blocked_by_user`） |
| 同じ key の既存の弱い Memory | 新しい Version（`active`）、前の Version は `superseded`、`supersedes` の関係。`supersedes` が別の key なら、その Memory も（Confirmed でなければ）同様に置き換える。`conflicts_with` は関係を足すだけ |
| 古い Turn の結果 | 書かない（`stale`）。下の「順序」 |

書く Version は `memory_type = 'worker_candidate'`、`title` は key、`freshness_policy = 'permanent'`、`actor_type = 'system'`、出典は `memory_sources`（Conversation と Message）です。
Memory の Query の ACL（`readable_memory_versions`）は、他の User にも、同じ Project の Member にも、この Memory を見せません（`tests/test_journal_consolidator.py`）。

- **順序（古い Turn が新しい Memory を上書きしない）。** Claim の順は優先度で、適用時に Event の順で守ります。Memory の現在の Version を作った Entry の順序の印を `memory_consolidation_keys` に持ち、Candidate は**それより新しい**ときだけ適用します（同じ会話は `event_sequence`、会話が違えば記録時刻）。古い結果は `stale` として Outcome に残り、Memory に書きません。`supersedes` で別の key の Memory を退役させるときは、**その key の順序の印も同じ Transaction で今回の Entry へ進めます**（退役より古い Observation が後から終わっても、退役した Memory は戻りません。退役より**新しい** Observation だけが戻せます）。逆に、対象の key を、今回の Entry より新しい Turn がすでに更新していれば、古い Turn の `supersedes` はその Memory を退役させません（`ide` 自体は書きます）。key ごとの Advisory Lock（Hash 順に取る）が同じ key の適用を直列にし、`(memory_id, version_number)` の Unique と `UPDATE ... WHERE status = 'active'` の行数が、手動編集など Lock を取らない書き込みとの Lost Update を失敗にします（Transaction は戻り、Job は新しい状態で再試行）。
- **Version を退役させる変更は、Actor を名乗ります。** Version の `status` の変更（`superseded` への退役。`applier._supersede` の 1 か所だけ）は、Database の Trigger が `memory_metadata_changes` に、変更前後の `status` と Actor つきで記録します。Actor を名乗らない変更は、Revision `0071`（PR #109）以降は `actor_type` の NOT NULL で失敗します（Trigger は緩めていません）。Consolidator は、同じ Transaction の `UPDATE` の直前に `metadata_change_actor(ActorType.SYSTEM)` を実行します。**Actor は `system`（背景の Memory Worker）で、会話の Owner ではありません**: Owner を名乗ると、履歴が「Owner が手で退役させた」と答えてしまうためです（書く Version の `actor_type` も `system`）。退役させた Version 1 つにつき履歴が 1 行で、新しい Version の INSERT や、何も退役させない結果（`duplicate`、保留、`stale`）は何も記録せず、Transaction が戻れば履歴も戻ります。Migration `0041` は `0071` より後（`0023` の後）に適用されるため、履歴の `status` の列は常にあり、`tests/test_journal_status_history.py` は履歴の行を常に検査します。
- **出力の中の順序に依存しません。** 1 つの出力の項目は、参照される Memory を先に適用します（`supersedes` で退役させる key、`conflicts_with` の key。`rules.processing_order`）。`y`（`x` を退役させる）が `x` より先に並んでいても、`x` が先に書かれてから `y` が退役させます。循環（`a` が `b` を、`b` が `a` を退役させる）は、並んだ順に適用し、退役で進めた順序の印を、次の項目が見ます。同じ key の 2 番目以降は `duplicate_key`、同じ key を退役させる項目が 2 つあれば、先に並んだ方が退役させます。
- **適用は 1 Transaction です**（Lease の確認、Candidate、Entry の `consolidated`、Job の `completed`）。Lease の確認は Job の Row Lock の後なので、Lease を失った Worker の結果は捨てられます。失敗した書き込みは全部戻ります（途中まで書いた出力は残りません）。
- **GPU が使えないとき。** Worker の `WorkerUnavailableError` は Job を遅延つきで戻すだけで、Entry は `pending`、Raw は保存済みです。GPU が復帰して遅延が過ぎれば、Event の順（同じ優先度では古い Entry から）に再開します（`tests/test_journal_gpu_unavailable.py`）。
- **Privacy。** Log、エラー、`repr`、Audit に、会話の本文・key・内容を出しません（Job の ID と閉じた Code だけ。Worker の例外の文言は読みません）。`PendingObservation` と `WorkerMemory` は本文を `repr` から外しています。Outcome（保留した Candidate の本文を含む）は Owner の行にあり、Conversation と一緒に消え、Admin にも見せません。

### Database と権限

Migration `0041` の `down_revision` は `0023` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087 → 0022 → 0083 → 0043 → 0030 → 0027 → 0071 → 0086 → 0088 → 0023 → 0041`。その後に `0034`、`0108` が続く）。Revision ID は Issue 番号で、鎖の順序ではありません。統合時に Orchestrator が並びを確認します。
Application の Role には、Service が実行する最小の権限だけを与えます（[上の規則](#migration-は-application-の-role-に権限を与えるcontributor-向けの規則)）。

| Table | 与える権限 | 理由 |
| --- | --- | --- |
| `memory_journal_entries` | SELECT、INSERT、UPDATE（`state`、`consolidated_at`、`outcome` のみ） | 保存（INSERT）と、整理の結果（UPDATE。`SELECT ... FOR UPDATE` はこの UPDATE 権限で足りる）。会話・Message・Turn・Sequence・Owner・Context・時刻は書き換えられず、DELETE も与えない（Conversation と一緒に消える） |
| `memory_consolidation_queue` | SELECT、INSERT、UPDATE（`status`、`available_at`、`attempts`、`deferrals`、`claim_count`、`claimed_by`、`claimed_at`、`lease_expires_at`、`last_failure`、`finished_at` のみ） | Enqueue と、Claim・延長・失敗・完了。`entry_id`、優先度、`enqueued_at` は変えられず、Queue 済みの Job を優先度の変更や付け替えで操作できない。DELETE なし（完了・Dead の Job は履歴） |
| `memory_consolidation_keys` | SELECT、INSERT、UPDATE（`applied_conversation_id`、`applied_event_sequence`、`applied_recorded_at` のみ） | key の登録と、順序の印の更新。Owner と Memory は変えられない。Memory と一緒に消える |
| `messages`、`conversations`、`memories`、`memory_versions`、`memory_relations`、`memory_sources`、`memory_metadata_changes` | Revision `0040` のまま | Journal は Message の INSERT、Conversation の行 Lock（`FOR NO KEY UPDATE` は `updated_at` などの UPDATE 権限で足りる）、Candidate の INSERT と `memory_versions.status` の UPDATE だけを使う。Version の本文・`confirmation_state`・Scope は書き換えられない。`memory_metadata_changes` への INSERT は、Version の `status` の変更を記録する Trigger（Revision `0071`）が、書き込む側の権限で行う |

`tests/test_journal_grants.py` は、Journal、Queue、Consolidator の Test を非 Superuser の Role で実行し、権限が過不足ないこと、書き換えを禁じた列と Schema の変更が拒否されることを検査します。

### 承認された判断

[Decision 0018](../../docs/decisions/0018-memory-journal-consolidation-policy.md)（Approved、2026-09-26 に Human が承認。8 点すべて推奨どおり）の次の点は、承認された方針です。

1. Worker の `confirmed` は `observed` に下げる（Confirmed は User の確認だけ）。
2. すべての Candidate を `user` Scope に置く（`project` / `repo` は推奨として残し、範囲を広げるのは確認 Flow）。`shared` は書かない。
3. 高リスクの領域（key と内容、英日の語）は保留する。語彙は暫定。
4. 優先度は呼び出し側が決める（本文の Keyword では決めない）。
5. Timeout は失敗として数え、Worker が使えないことは数えない。
6. Queue の数値（Lease 300 秒、Worker 120 秒、失敗 5 回、Backoff 30 秒から 15 分、Batch 10、Lock の待ち 3 秒）は暫定値として承認された。
7. 保留した Candidate の本文は Entry の `outcome` に持つ。
8. Dead Letter の復旧は運用（`enqueue`）で、自動の再投入は置かない。

### 制限と未確認の点

- HTTP の Endpoint、Worker の Process（`run_batch` を呼び続ける Loop）、User 向けの「再試行」、通知はありません。
- **Worker は Test の `ScriptedWorker`（Model なし）でだけ確認しています。** 実 GPU・実 Model の Adapter、Prompt（既存 Memory を渡して `supersedes` を出させる）、Benchmark で採用された Model との接続は未確認です。
- 高リスクの語彙（英日）は暫定値として承認されたもので、見逃しと過剰な保留がありえます（Decision 0018）。key の正規化はしないので、同じ意味の別の key は別の Memory になります。
- Conflict / Freshness / Retrieval / Confirmation Flow（PAW-042、043、044）は含みません。関係は最小（同じ key の置き換え、`supersedes`、`conflicts_with`）で、鮮度は `permanent` 固定、Embedding と Markdown Projection は行いません。
- 数値（Lease 300 秒、5 回、Backoff、Batch 10、上限の件数と文字数）は実測に基づかない暫定値で、`journal/limits.py` にあります。
- 同じ key を別の User が使っても Memory は別ですが、User ごとの Advisory Lock の名前空間は、Hash の衝突で無関係な key を直列にすることがあります（正しさには影響しません）。
- Worker の呼び出しの間は Lease を延長しません（`worker_timeout_seconds` は Lease の半分以下でなければなりません）。それを超えても、結果の適用は Fencing が拒否します。
- Journal を通らない Message の追加は、Sequence を守りません（Unique 制約が衝突を失敗にします）。

### Test

`tests/test_journal_*.py`。純粋な Test（Database なし）は、引数の検証（`..._argument_validation.py`。すべてのメソッド × 引数 × 不正値の表で、Authorizer と Database に触れる前に拒否されること）、Worker の契約（`..._worker_contract.py`）、規則（`..._rules.py`）、
実 PostgreSQL の Test（`PAW_TEST_DATABASE_URL` がないと Skip）は、Journal（`..._service.py`）、Queue（`..._queue.py`）、Consolidator（`..._consolidator.py`）、失敗と Lease の Fencing（`..._failures.py`）、GPU が使えないとき（`..._gpu_unavailable.py`）、
同時実行（`..._concurrency.py`。Sequence の一意性と Commit 順、Lock の待ち、競合する Consolidator）、Schema の制約（`..._schema.py`）、Migration（`..._migration.py`。上げ下げ、Model との差分、Catalog の比較）、権限（`..._grants.py`）です。

## Research Scratch Store

[PAW-050](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/42)（Revision `0050`）で実装しました。
`paw_backend/research/scratch/` は、Web / Research の調査結果を **`created_at + 24 時間`** だけ置く一時保存です。
**Long-term Memory とは別の Table** で、どちらの向きにも Foreign Key はありません。Long-term Memory へ自動では保存しません（[要件](../../REQUIREMENTS.md)の「Memory promotion」）。
**HTTP の Endpoint はありません。** `ScratchStore` は `TaskService` と同じく認可を行わず、権限の確認は呼び出す側（API 層）の仕事です。

| ファイル | 内容 |
| --- | --- |
| `models.py` | `research_scratch_items`、`research_scratch_leases` の Model |
| `limits.py` | TTL と各種の上限（Test が DB の CHECK 制約との一致を検証） |
| `records.py`、`errors.py` | 返す値（`ScratchItem`、`Lease`、`PurgeResult`）と型付きの Error |
| `validation.py` | 引数の検証（DB を使わない純粋関数） |
| `service.py` | `ScratchStore`（Clock は注入） |
| `janitor.py` | `ScratchJanitor`: `purge_expired` を定期的に呼ぶ Loop（`sleep` は注入）。`create_app` の Lifespan が起動する |

### Table

| Table | 内容 |
| --- | --- |
| `research_scratch_items` | 調査結果 1 件。`query`、`title`、`summary`、`content`（`summary` か `content` のどちらかは必須）、`source_metadata`（JSON Object。URL、種別、`fetched_at`、`published_at`、抽出した Claim など。16 KiB まで）、`created_at`、`expires_at`、`pinned`（Pin）、`saved`（User の明示保存）、`promotion_state`（`none` / `pending` / `promoted` / `rejected`）、`promotion_requested_at` |
| `research_scratch_leases` | 「今使っている」印。`(item_id, holder_id)` が Key。`holder_id` は Task や Worker の実行の UUID |

- **TTL**: `expires_at = created_at + interval '24 hours'` を CHECK 制約で強制します（Generated Column は `timestamptz + interval` が immutable ではないため使えません）。`expires_at` は変更しません。延期は TTL の延長ではなく削除の保留です。
- **Project / Task の関係**: `project_id` も `task_id` も**素の UUID**で、Foreign Key はありません（`projects` は Revision `0026` で、外部キーは後の Revision で付けられます。`task_id` の理由は [Decision 0013](../../docs/decisions/0013-research-scratch-task-relation.md)（2026-09-25 に承認）にあります）。Task を削除しても、削除が調査結果に止められることも、Pin 済みなどの調査結果が Task と一緒に消えることもなく、Item は `task_id` を保ちます（`list_items(project_id, task_id=...)` で読めます）。期限切れの削除は Task と無関係に働きます。`add` は、Task の行を `FOR KEY SHARE` で Lock して、Task が存在し、その `project_id` が同じであることを確認します（存在しない Task と他の Project の Task は区別しません）。**DB は `task_id` の存在を検査しません**（この確認が唯一で、削除された Task を指す `task_id` は残ります）。
- 全ての Method は `project_id` を受け取り、その Project の中だけで Item を探します。他の Project の ID は「存在しない」と同じ扱いです。

### 削除の延期

次のどれかに当てはまる Item は削除を延期します（**exempt**）。

- **Pin 済み**（`pinned`）。一時的に残す印です。
- **User が明示保存**（`saved`）。要件は「Pin 済み」と「User が明示保存」を別の延期理由として挙げているため、Pin とは**別の独立した印**にしています（[Decision 0013](../../docs/decisions/0013-research-scratch-task-relation.md)（2026-09-25 に承認）の「Pin と明示保存」）。
- **Memory 昇格の確認中**（`promotion_state = 'pending'`）。
- **使用中**（`expires_at > now` の Lease が 1 つ以上ある）。

Item は `now < expires_at` または exempt のとき **見える**（visible）ことにします。見えない Item は、`purge_expired` がまだ行を消していなくても、全ての Method で「存在しない」（`ScratchItemNotFoundError`）です。
挙動が Janitor の実行時刻に左右されないようにするためです。期限切れで exempt でない Item は、Pin も保存も Lease も昇格要求もできません（復活させない）。
最後の exempt 理由が終わる（Unpin、Unsave、Lease の終了・Release、昇格の解決）と、期限切れの Item は見えなくなり、次の `purge_expired` が削除します。延期用の別の状態や Queue はありません。

- **Pin と保存は独立。** `pin` / `unpin` は `pinned` の 1 列だけ、`save` / `unsave` は `saved` の 1 列だけを、Item の行を Lock した後の 1 つの `UPDATE` で変えます（もう一方の印は読み直した値のまま残り、同時の変更を失いません）。`unpin` は保存を消さず、`unsave` は Pin を消しません。どちらか一方でも立っていれば Item は残り、**両方**が下りて TTL が過ぎたときに限り、次の `purge_expired` が削除します。TTL は延びません。どちらも冪等で、探し方は `pin` と同じです（存在しない・他の Project・見えない Item は `ScratchItemNotFoundError`）。Test は `test_scratch_saved.py`（Pin + 保存の後の `unpin` で Purge を越えて残る、保存だけ、Pin だけ、両方を下ろすと TTL の後に削除される、`unpin` と `unsave` の同時実行、Lock を待つ間に他方の印が変わっても消えない）と `test_scratch_purge.py` です。
- **Lease**: `acquire_use` が `lease_seconds`（既定 300、1〜3600）の Lease を作ります。同じ Holder の再取得は更新（短くもできる）、Holder ごとに別の行、同時に有効な Lease は 1 Item に 16 まで（`ScratchLeaseLimitError`）。
  Lease は `[leased_at, expires_at)` の間だけ有効で、更新も Release もされなければ最長 1 時間（CHECK 制約）で終わります。落ちた Worker が Item を固定し続けることはありません。期限切れの Lease は次の `acquire_use` が消します。`release_use` は何度呼んでも、Item が既に消えていても Error になりません。
- **昇格**: `request_promotion` で `pending`（`none` と `rejected` から。`pending` は何もしない。`promoted` は `ScratchStateError`）。`resolve_promotion(outcome)` で `promoted` / `rejected`（`pending` のときだけ。同じ結果の再実行は何もしない。それ以外は `ScratchStateError`）。Store は Memory Candidate を作りません。それは昇格の Flow の仕事です。

### Purge と同時実行

`purge_expired(now=None, batch_size=500)` は全 Project を対象に、`expires_at <= now` で exempt でない行を最大 `batch_size`（1〜5000）件、1 Transaction で削除します。`PurgeResult(purged, deferred, has_more)` の意味は次のとおりです。

- `purged`: 削除した行数。`deferred`: 期限切れで exempt のために残っている行数（複数の理由があっても 1）。`has_more`: バッチに入りきらなかった削除対象が残っている（呼び出し側は繰り返す）。
- 古い exempt の行がバッチを埋めて削除対象を飢えさせないよう、exempt の行は選択の段階で除外します。

同時実行の規則（`service.py` の冒頭にも書いています）。

1. Item / Lease を変える操作は、先に Item の行を `SELECT ... FOR UPDATE` で Lock します（待ちます）。Lock 待ちは `lock_timeout_ms`（既定 5000）で `ScratchBusyError` になります。読み取り（`get`、`list_items`）は Lock も待ちもしません。
2. `purge_expired` は待たずに `FOR UPDATE ... SKIP LOCKED` で候補を Lock し、**別の Statement** で exempt を再確認して削除します。Purge の Snapshot の後に Commit された Lease / Pin も見えるため、Purge より前に取得された Item は消えません。Lock 中の行は飛ばされ（数にも入らない）、次の呼び出しが扱います。Purge が先に Lock した場合、待っていた操作は「存在しない」になります。
3. 2 つの Purge が同時に動いても、各行は 1 回だけ削除されます。

### Project 削除時の扱い（Issue #88、Decision 0028）

`purge_projects(project_ids)` は、`ProjectService.purge_expired` が Deleted にした Project の ID を受け取り、その Project の Item を **`pinned` / `saved` / `promotion_state` / Lease に関わらず全て削除**します（`RepositoryService.purge_projects` と同じ、Decision 0008 の「各領域の Service が消す」分担）。
Project 自体は素の UUID の参照（外部キーなし）なので、対象は呼び出しごとに `projects.status = 'deleted'` を確認してから絞り込み、まだ Deleted でない Project の Item には触れません。Backend 自身の Orchestrator だけが呼ぶ内部 Method（User も Agent も呼べません）で、`project_ids` は最大 `MAX_PURGE_PROJECTS`（500）件、空でも Error にはならず `()` を返します。少なくとも 1 件の Item を消した Project の ID だけを返し、冪等です（2 回目の呼び出しは何も見つけません）。Leases は Item と一緒に消えます（外部キーの `CASCADE`）。
削除の理由は「TTL の猶予」ではなく「Project 自体がもう無い」ことなので、`purge_expired` の exempt 判定（Pin・保存・使用中・昇格確認中）は適用しません。新しい Role 権限は不要です（Migration `0050` の DELETE をそのまま使います）。Test は `tests/test_scratch_purge.py::PurgeProjectsTest`、`tests/test_scratch_grants.py::PurgeProjectsAsAppRole`。

### 呼び出し側の認可（提案）

Endpoint は次の Issue の仕事です。次の対応を提案します（未強制）。読み取り（`get`、`list_items`）は `project.read`。`add`、`acquire_use`、`release_use`、`pin`、`unpin` は `project.task.run`。`pin`、`unpin` は Agent へ委任できます。
**`save`、`unsave` は User 本人だけができる操作で、Agent へ委任できません**（[Decision 0013](../../docs/decisions/0013-research-scratch-task-relation.md)で 2026-09-25 に承認。要件の「User が明示保存」は人の意思表示であり、Agent が調査結果を TTL から免れさせられないようにするためです）。`ScratchStore` 自体は認可をしないので、この制限は呼び出し側（API 層）が強制します。`save`、`unsave` を、Agent の権限（委任元 User と `AgentGrant` の積集合）では呼べない経路にしてください。専用の Capability を新設するかと、その id はここでは決めていません。新設するときは、委任不可（`CapabilityInfo.delegable=False`）にしてください（[Decision 0004](../../docs/decisions/0004-rbac-capability-and-audit-policy.md) は、Capability を追加するときに委任の可否を明示することを求めます）。
`request_promotion` は `project.memory.use`、`resolve_promotion` は `project.memory.manage`（Agent へ委任できない: 調査結果を Agent の判断だけで Long-term Memory へ送らないため）。`purge_expired`、`purge_projects`（Decision 0028）は Backend 自身の Janitor / Orchestrator だけ（User も Agent も呼べない）。

### 上限と入力の検証

`query` 1000 文字、`title` 500、`summary` 8000、`content` 100000（Unicode の Code Point）、`source_metadata` は Compact な UTF-8 JSON で 16384 Byte・深さ 6・Key 128 文字。
整数は ±(2^53 - 1)、浮動小数点は有限で 0 か 1e-6 以上 1e15 未満（PostgreSQL は数値を 10 進で持つため、極端な指数で Size の上限が意味を失うのを防ぐ）。
型は変換しません（`"false"` は真偽値でなく、`bool` は `int` でなく、UUID の文字列は UUID でない）。NUL と UTF-8 にできない文字は拒否します。
Error の Message は固定文字列（Field 名と理由の語彙）で、入力の内容・ID・DB の Message を含みません。DB の Error（接続断など）は加工せず伝わりますが、SQL の引数を含みうるため、呼び出し側は `str(error)` を User へ見せないでください。

### 実装の経緯

`validation.py` と `service.py` は、当初 Local Model（Qwen3-Coder-30B-A3B）に実装させる計画でした。仕様（Contract、Model、Migration、Test）は Claude が先に書き、Local Model の合格基準は Test だけでした。
Local Model の試行は収束せず、構文エラーを含む部分的なコードしか作れなかったため、**この 2 つの Module は Claude の参照実装**です（人間の判断が必要な点は下記）。
Test は参照実装で成り立つことを確認しながら書いたものです。Local Model の試行の前に確定しており、その後の変更は、負荷の高い環境で 20 件の同時 `acquire_use` が Lock Timeout に達しないよう、その 1 件の Test の `lock_timeout_ms` を伸ばしただけです。

### Janitor（期限切れの削除）

`ScratchStore` は期限切れの Item を全ての Method で見えなくしますが、行と調査内容を消すのは `purge_expired` だけです。呼ぶ処理がなければ 24 時間の TTL は DB で実施されません。
`janitor.py` の `ScratchJanitor` がその Loop です。`create_app` の Lifespan が、**DB が設定されていて `PAW_SCRATCH_PURGE_INTERVAL_SECONDS` が 0 より大きいとき**だけ、Heartbeat や権限の Diagnostic と同じ場所で起動します。

- **間隔。** `PAW_SCRATCH_PURGE_INTERVAL_SECONDS`（既定 3600、`0` で止める。それ以外は 60〜86400 で、1〜59 と範囲外は起動時の設定 Error）。起動の 30 秒後（間隔が短ければその間隔）に最初の Tick、その後は間隔ごとです。すぐには実行しないので、起動処理や Diagnostic と競合せず、すぐ止められた Backend は Purge の接続を開きません。
- **1 回の Tick。** `purge_expired` を 500 件の Batch で、これ以上消せる行がない（`has_more` が偽）まで呼びます。1 Tick は最大 100 Batch（5 万行）で、上限に達して残りがあれば、次の Tick は 5 秒後です。Batch は 1 Transaction なので、途中で失敗しても、済んだ Batch の削除は残ります。
- **削除の条件は Store のまま。** 期限は Store の Clock が決めます。Pin 済み・保存済み・使用中（Lease）・昇格確認中の Item は消えず、その事情が終わった後の最初の Tick で消えます。TTL は延びません。Long-term Memory には触れません。
- **失敗。** Tick が失敗しても Loop は止まりません。WARNING に**例外の型名だけ**を出し（Message、SQL、調査内容は出さず、Traceback も付けません）、30 秒から倍にして間隔まで待ち、成功で元に戻ります。削除できた件数は INFO に出します。
- **停止。** Lifespan の終了で Cancel し、`PAW_SHUTDOWN_TIMEOUT_SECONDS` の範囲で待ってから `Database.dispose()` を呼びます（Diagnostic と同じ）。Purge が Query の途中でも、PostgreSQL が応答しなくても、Janitor はその場で終わります（下記「止まらない PostgreSQL」）。待ちを打ち切って Task を見捨てるのは、Cancel を無視する Task だけで、その数を WARNING に出します。
- **複数 Process。** それぞれが Janitor を持ってかまいません。`purge_expired` は `SKIP LOCKED` なので、互いに待たず、同じ行を二重に消しません（`test_two_janitors_at_once_delete_every_row_exactly_once`）。
- **権限。** `PAW_APP_DATABASE_ROLE` の Role のままで動きます。Migration `0050` の SELECT / DELETE だけを使います（`test_scratch_grants.py` が Janitor の Test もその Role で実行します）。
- **Test。** `test_scratch_janitor.py`（Fake の Store と `sleep`）、`test_scratch_janitor_settings.py`、`test_scratch_janitor_lifespan.py`（起動する・しない、Cancel が `dispose` より先、待ちが有界）、`test_scratch_janitor_postgres.py`（実際の PostgreSQL で期限切れの行が消え、Pin・使用中・昇格確認中は残る。Application 全体でも確認。`StalledPurgeTest` は PostgreSQL の前に置いた Proxy を Purge の途中で止めて、Cancel と `dispose()` がその場で Purge を止めることを確かめます）、`test_scratch_janitor_stall.py`（応答しない PostgreSQL の Fake で、Purge の途中の Janitor が Lifespan の終了で本当に終わること、Process も遅れずに終わること）、`test_database_run_abortable.py`（`Database.run_abortable` の Commit・Rollback・同時数・Cancel）、`test_database_slot_wait.py`（空き待ちの Cancel と `dispose()`。応答しない PostgreSQL の Fake を、`database_pool_size=1` の唯一の空きを持ったまま止まる呼び出しにして確かめます）。

**止まらない PostgreSQL。** PostgreSQL が接続を受け付けたまま応答しなくなると、通常の Pool の Query は Cancel でも止まりません（psycopg がサーバに Cancel を頼んで、答えを待ちます。約 10 秒、libpq が 17 未満なら Interpreter が終了時に待つ Thread から）。Lifespan の待ちは `PAW_SHUTDOWN_TIMEOUT_SECONDS` で打ち切れても、Task と接続は残り、Process の終了が遅れます（独立 Review の指摘）。そこで `purge_expired` は、Transaction 全体を `Database.run_abortable` で実行します。

- Pool を使わない**専用の接続**で、Purge 専用の Task の中で動きます。Janitor はその Task を待つだけです。
- Janitor の Cancel と `Database.dispose()` は、その接続の **Socket を閉じます**（起動時の Diagnostic の `fetch_abortable` と同じ仕組み）。実行中の文はすぐ失敗し、サーバー側の Transaction は接続が切れたときに Rollback されます。接続を開く途中や、SQLAlchemy が新しい接続で最初に実行する Query の途中でも同じです（接続は作った時点で登録します）。
- `SKIP LOCKED`、行の Lock、2 つ目の文での再確認、`lock_timeout_ms` と `ScratchBusyError`、`purge_probe` は変わりません。Transaction が途中で止められても、消す文が Commit されるのは全体が成功したときだけで、次の Tick が同じ仕事をやり直します（冪等）。`COMMIT` が既にサーバーへ届いていた場合は、適用されていることがあります。
- Test は、応答しない PostgreSQL の Fake（`HangingPostgres`）で、Lifespan の終了が待ちの上限を使い切らず Janitor が終わること、Process が遅れず終わること（libpq 17 と、17 未満の Thread による Cancel の両方）を、PostgreSQL の前に置いた Proxy で、Purge の Transaction の途中（行を選んで Lock した後）で止めた場合を確かめます。実装を Pool 経由の Transaction に戻すと、どちらも失敗します。

限界: 接続は 1 Batch ごとに開いて閉じます（1 Tick に最大 100 回）。Purge には**独自の時間切れがありません**。アプリケーションが動き続けたまま PostgreSQL だけが止まると、Tick は接続が失敗するか Janitor が止められるまで待ちます（以前の Pool 経由でも同じで、この Issue では時間切れを足していません）。

### 制限と未確認の点

- 削除は Janitor の間隔だけ遅れます（既定で最大約 1 時間）。ただし、期限切れの Item は削除の前から全ての Method で「存在しない」ので、読み取りは Janitor に依存しません。Janitor が動かない間（`PAW_SCRATCH_PURGE_INTERVAL_SECONDS=0`、`PAW_DATABASE_URL` 未設定、Process の停止、30 秒より短い間隔での再起動の繰り返し）は、期限切れの行と内容が DB に残ります。Janitor の停止や失敗を知らせる仕組み（Metrics、Alert）はなく、あるのは Log の WARNING だけです。詳しくは[Janitor](#janitor期限切れの削除)。
- `task_id` は素の UUID なので、Task を削除した後は存在しない Task を指し、DB はそれを検査しません（存在の確認は `add` の時点だけ）。[Decision 0013](../../docs/decisions/0013-research-scratch-task-relation.md)で、この選択が承認されています。
- Claim と Source の対応（Evidence / Provenance）は [PAW-052](#evidence--claim-provenance) です。ここでは `source_metadata` に置くだけで、構造化しません。
- 1 Project あたりの Item 数の上限（Quota）は持ちません。
- Purge の「Snapshot の後に Commit された Lease」の Race は、実際の同時実行では起こしにくい時間窓です。Test は `purge_probe`（Test 用の接続点）で、その瞬間に exempt が現れる状況を決定的に再現して確認しています。同時実行の Test は複数回繰り返して安定を確認していますが、時間窓そのものを外部から狙って再現しているわけではありません。
- Migration `0050` の `down_revision` は `0031` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050`）。
- **Application Role の権限。** 共通の `grant_app_privileges`（PAW-025）で、`ScratchStore` が実行する文に必要な最小の権限だけを付けます。`research_scratch_items` は SELECT / INSERT / DELETE と、UPDATE は `pinned`・`saved`・`promotion_state`・`promotion_requested_at` の 4 列だけ、`research_scratch_leases` は SELECT / INSERT / DELETE と、UPDATE は `leased_at`・`expires_at` だけです。したがって Application は `expires_at`（Item の期限）、内容、`project_id` などを SQL で書き換えられず、TRUNCATE と Schema の変更もできません。`test_scratch_grants.py` は、この Role で `ScratchStore` の Test を全て実行し、上の権限の一致と、禁止した文の拒否を確かめます。

### 人間の判断が必要な点

1. **昇格の確認中（`pending`）の期限。** 期限がないため、確認の Flow が止まると、その Item は残り続けます（`promotion_requested_at` で見つけられます）。期限を付けるか。
2. **「User が明示保存」（[Decision 0013](../../docs/decisions/0013-research-scratch-task-relation.md)で承認済み）。** [要件](../../REQUIREMENTS.md)の「Pin 済み」と「User が明示保存」は別の延期理由なので、Pin を 1 つの真偽値で兼ねると `unpin` が保存まで消して期限切れの Item を削除させてしまいます（Review の指摘）。そこで Pin（`pinned`）と保存（`saved`）を**独立した 2 つの印**にしました（情報を失わない最小の案）。承認された内容は次のとおりです。保存と Pin は UI・一覧で今は区別しない。保存済み・Pin 済みの件数の Quota は今は持たない。`save` / `unsave` は User 本人だけができる操作で Agent へ委任できない（`pin` / `unpin` は従来どおり）。誰が・いつ保存したかは記録せず、1 人の `unsave` で保存の印が消える。保存に最大の期間は付けない。
3. **Claim と Source の置き場所。** PAW-052 まで `source_metadata`（16 KiB まで）に置きます。
4. **Task を削除したときの `task_id`。** Review は、最初の実装（`tasks.id` への Foreign Key、`ON DELETE SET NULL`）は Task の削除で `task_id` を失い、Pin 済みの Item が Project / Task の関係を保てないと指摘しました。要件は Task 削除時の扱いを定めていないため、[Decision 0013](../../docs/decisions/0013-research-scratch-task-relation.md)（2026-09-25 に承認）として、Foreign Key を持たない素の UUID にしました。Task の削除は止められず（`RESTRICT` は止める）、Pin 済みは消えず（`CASCADE` は消す）、期限切れは消え、関係は残ります。代わりに DB は存在を保証せず、削除された Task を指す `task_id` が残ります。`RESTRICT` など別の選択にするか、Task を論理削除にして Foreign Key に戻すかは、Task の削除の方針（物理か論理か）や Project の Table が入ったときに、新しい Decision で見直します。
5. **認可の対応。** 上の「呼び出し側の認可（提案）」で、特に `resolve_promotion` を委任不可の `project.memory.manage` にする点。
6. **Quota。** Item 数の上限。保存済み・Pin 済みの件数の上限は、[Decision 0013](../../docs/decisions/0013-research-scratch-task-relation.md)で今は持たないと承認されています。
7. **Janitor の既定値。** 間隔（1 時間）、起動の 30 秒後に最初の Tick、1 Tick の上限（500 件 × 100 Batch）。仕様に数値がないため、最も単純な値を選びました。
8. **PostgreSQL が止まったときの終了。** Review の指摘に従い、Purge は中断できる専用の接続で行い、Cancel と `dispose()` で接続の Socket を閉じます（上の「止まらない PostgreSQL」）。残る判断は、Purge の 1 Batch に**時間切れ**を付けるか（付ければ、応答しない PostgreSQL の間も Janitor が自分で諦めて次の Tick に進みます。値は仕様にないため付けていません）と、1 Batch ごとに接続を開くコストを許すかです。

## Research Provider Adapter

[PAW-051](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/43) で実装した、Research の Provider を抽象化する層です（`paw_backend/research/providers/`）。
設計は [要件](../../REQUIREMENTS.md)の「Web Research / Knowledge Layer」（Provider abstraction、Privacy）に従います。
**実際の Provider は含みません。** Direct Web、Docs、GitHub、OpenCode の Adapter は Credential と Network Policy が必要なため、別の Issue で実装します。
**HTTP の Endpoint も、Research Scratch（PAW-050）への保存もありません。** この層は検索結果を返すだけで、何も保存しません。

Main Agent が使うのは `ResearchBroker` だけです。
Provider の違い（API の形、Response の形、失敗の仕方）は Broker が吸収し、Main Agent には常に同じ形の `ResearchResult` が返ります。

| Module | 内容 |
| --- | --- |
| `contract.py` | `ProviderKind`、`SourceType`、`ResearchRequest`、`ProviderHit` / `ProviderDocument`（Adapter が返す）、`SourceMetadata` / `ResearchItem` / `ResearchError` / `ResearchResult`（Main Agent が受け取る）、`ResearchProvider`（Protocol） |
| `errors.py` | 閉じた `ResearchErrorCode`、`ProviderFailure`（Provider が分類済みの失敗を報告する）、Registry 等の例外 |
| `guard.py` | `CancelGuard`: 同期で動く Adapter の Code が要求した Task の Cancel を取り消す（Registry と Broker が使う） |
| `locator.py` | `canonicalize_locator`: URL の正規化と無害化 |
| `normalize.py` | `normalize_hits`（Provider の Response を検証して統一形式へ）、`merge_items`（交互配置・重複除去・件数制限） |
| `registry.py` | `ProviderRegistry`: 登録時の Interface 検証、一意な名前、決定的な順序 |
| `preflight.py` | `SearchPreflight`（Protocol）: Provider を呼ぶ前に Request を書き換える・拒否する差し込み口（PAW-053 の Privacy Filter が実装する。`gather` に必須）、`PreflightNotConfiguredError` / `PreflightRequiredError` |
| `broker.py` | `ResearchBroker.gather` / `fetch`: 並行実行、Timeout、失敗の隔離 |
| `static.py` | `StaticProvider`: Test 用の Fake（Network を使わない） |

### Provider Interface

Adapter は `ResearchProvider`（Protocol）を実装します。

```python
class ResearchProvider(Protocol):
    name: str  # Registry 内で一意な ID（[a-z0-9][a-z0-9_-]{0,63}）
    kind: ProviderKind  # web / docs / github / opencode

    async def search(self, query: str, *, limit: int) -> Sequence[ProviderHit]: ...
    async def fetch(self, locator: str) -> ProviderDocument: ...
```

- `search` は最大 `limit` 件を **`list` か `tuple` そのもの**で返します（Subclass は不正な Response です。理由は下の「Broker の動作」4）。`fetch` は正規化済みの URL の文書を返します。
- Credential は受け取りません。Adapter は Backend Tool Broker から取得します（Secret Isolation）。Main Agent にも Request にも Credential は載りません。
- Adapter は自分で Retry せず、`asyncio.CancelledError` を握りつぶしません（Timeout は Cancel で実現するため）。
- 分類できる失敗は `raise ProviderFailure(ResearchErrorCode.RATE_LIMITED)` のように報告します。元の例外の文言は捨てます。
- `ProviderHit` / `ProviderDocument` に `private_source`（Private Repository 由来など）の既定値はありません。Adapter が必ず明示します。Provider 名や生の Payload を入れる欄もありません。

Registry は登録時に `name` と `kind` の形、`search` と `fetch` が `async def` であること、Signature が `search("q", limit=1)` と `fetch("https://x/")` を受け付けることを検証します。
不適合な Adapter は `ProviderInterfaceError`（失敗した Member 名だけを持つ）で拒否され、あとから「全 Provider が失敗した成功 Response」になることはありません。
`name` と `kind` は登録時に 1 度だけ読み、以後 Provider 側が変えても結果には影響しません。

**名前と種類の検査（Adapter の Object の Method を動かさない）。**

- `name` は、受け取った文字列そのものを `fullmatch` で `[a-z0-9][a-z0-9_-]{0,63}` に照合します。正規化した写しは照合しません。Pattern は ASCII だけで、`$` も `IGNORECASE` も使いません。そのため、全角の英数字、NFKC で ASCII と同じになる文字（合字、丸数字、Kelvin 記号、長い s など）、大文字、Zero-width 文字、前後や途中の空白、末尾の改行（`$` なら通る）は、全て `ProviderInterfaceError("name")` で拒否されます。NFKC・小文字化・`strip` で別の名前と一致させられることも、登録済みの名前と「見た目が同じ」名前が別に登録されることもありません（`test_research_registry.py` が、全 Unicode コードポイントを 1 文字目と 2 文字目に置いて、通るのが ASCII の `[a-z0-9]` / `[a-z0-9_-]` だけであることを確かめます）。
- `str` の Subclass（`StrEnum` の要素など）は、中身が合っていれば受け付けますが、Registry が保持するのは**厳密な `str` の写し**で、Adapter が返した Object そのものではありません。Subclass が `__hash__`・`__eq__`・`__lt__`・`__str__` などを上書きしていても、登録・`select()`・`gather()` が例外で失敗すること、一意性の検査をすり抜けて同じ名前を 2 つ登録すること、Log の文字列に Credential のような文字が入ることは起きません（[PAW-051 の独立 Review の指摘](../../docs/decisions/0012-research-provider-adapter-policy.md)）。写しは C の `str.encode` で作るので、上書きされた Method は呼びません。
- 型は `type()` で読みます（`isinstance` は Object の `__class__` を信じます）。`__class__` で `str` や `ProviderKind` を名乗るだけの Object は、`re` の `TypeError` などの別の例外ではなく、`ProviderInterfaceError("name")` / `("kind")` になります。`kind` は `ProviderKind` の要素そのものだけを受け付けます（Member を持つ Enum は継承できません）。
- 範囲: これは Adapter が返す `name` と `kind` の話です。`ProviderRegistry.get(name)` の引数と、呼び出し元が作る `SourceMetadata.provider_id` は、呼び出し元（Tool Broker）の Code で、この層は写しません（Broker が返す値は Registry の写しです）。

**Adapter の属性の読み取り（登録の窓）。** `register` と `validate_provider` が `name`、`kind`、`search`、`fetch` を読む部分と、`search` / `fetch` が返した Object を `inspect` で調べる部分は、Adapter の Code（Property、`__getattribute__`、`__getattr__`、Descriptor、`__class__`、`__signature__`、`Signature.bind`）が動く窓です。

- Member ごとの窓の中で Adapter が出した例外は、`BaseException`（`CancelledError`、`KeyboardInterrupt`、`SystemExit`、`GeneratorExit` を含む）を全て、その Member の固定の `ProviderInterfaceError("name" / "kind" / "search" / "fetch")` になります。Adapter の文言や例外 Object は Error に入らず、`__cause__` / `__context__` にも付きません（`try` の外で送出するため。Log に `exc_info` を付けても Adapter の文言は出ません）。`register` が失敗しても Registry は変わりません。
- 例外を出さずに `asyncio.current_task().cancel()` を呼んで値を返す Hook は、Broker と同じ `Task.cancelling()` の Guard（`guard.CancelGuard`）で取り消し、その Member の `ProviderInterfaceError` にします。
- 登録は同期（`await` しない）です。本物の Cancel は窓の中には届かず、登録の前からあった Cancel の要求は残って、呼び出し元の次の `await` で届きます。
- 代償は Broker の同期の窓と同じで、窓の間（起動時の配線の数マイクロ秒）に Signal で届いた本物の `KeyboardInterrupt` も、不適合な Adapter として拒否されます（Decision 0012 の 10）。
- Test: `tests/test_research_registry.py` の `HostileMemberReadTest`（Property、`__getattribute__`、`__getattr__`、Descriptor が、4 つの Member それぞれで `RuntimeError`、`RecursionError`、Hook が敵対的な例外、`CancelledError`、`KeyboardInterrupt`、`SystemExit`、`GeneratorExit`、独自の `BaseException` を出しても、固定の `ProviderInterfaceError` になり、`str` / `repr` / `args` / 整形した Traceback と Log に Adapter の文言がなく、`__cause__` / `__context__` が空であること）、`HostileMemberProbeTest`（`__class__` を読むと出す Object、Metaclass の `__getattribute__` が出す Class、`bind` が出す `Signature` を `search` / `fetch` に持つ Adapter）、`RegistrationCancellationTest`（Cancel を要求して値を返す Hook の取り消し、前からある要求は残って次の `await` で届くこと、`CancelledError` を出しても呼び出し元は Cancel されないこと）。

### Request と Result

`ResearchRequest` は不変で、構築時に全項目を検証します。

| 項目 | 内容 |
| --- | --- |
| `query` | 1 〜 512 文字、空白のみ不可、改行・Tab を含む制御文字は不可。Privacy Filter（PAW-053）で最小化済みの Query を渡す。Broker は中身を見ず、書き換えない（pre-flight を設定した場合だけ、pre-flight が Query を差し替える。pre-flight の無い Broker は `unfiltered=True` を明示しない限り検索しない。[Research Privacy Filter](#research-privacy-filter)） |
| `max_results` | 1 〜 50（既定 10）。各 Provider に頼む件数と、結果の最大件数の両方 |
| `kinds` | `ProviderKind` の空でない `frozenset`（既定は全種類）。Provider 名では選べない |
| `time_budget_seconds` | 1 回の `gather` 全体の上限。0 より大きく 120 以下（既定 30） |

型は変換しません（`bool` は `int` ではなく、`set` や `list` は `kinds` になりません）。

`ResearchResult` は `items`（`ResearchItem` の tuple）、`errors`（失敗した Provider ごとに 1 つ）、`providers_queried`、`truncated`（`max_results` を超えて捨てた）を持ちます。
`providers_queried` により「見つからなかった」と「誰にも聞かなかった」を区別でき、`all_failed` で全 Provider の失敗を判定できます。

### 統一された Source Metadata

Provider の種類によらず、全ての `ResearchItem` は同じ `SourceMetadata` と本文 `text` だけを持ちます。

| 項目 | 内容 |
| --- | --- |
| `provider_kind` / `provider_id` | Registry が持つ値。Provider 自身の申告ではない |
| `locator` | 正規化済みの http(s) URL（次の節） |
| `title` | 空白を 1 つにまとめた Title（空でもよい、300 文字まで） |
| `retrieved_at` | 取得時刻（UTC）。1 回の `gather` で全 Item に同じ値 |
| `content_hash` | `sha256:` + `text` の UTF-8 の SHA-256。取得した Excerpt / 文書の Hash で、遠隔の文書全体とは限らない |
| `source_type` | `official_docs` / `official_github` / `primary` / `secondary` / `community` / `unknown`。Provider が宣言し、真偽の判定には使わない |
| `published_at` | 公開日時（UTC）。不明なら `None` |
| `private_source` | Private な Source かどうか。PAW-053 の Privacy Filter が使う |

`SourceMetadata.to_dict()` は JSON にできる形（Enum は値、日時は ISO 8601）を返します。
`SourceMetadata` 自身も、http(s) 以外、User 情報、Fragment、空白・制御文字を含む URL を拒否します。

License や `robots.txt` に関する項目はありません。要件と設計文書に定義がないため、決まってから追加します。

### URL の正規化

`canonicalize_locator` は、同じページを指す URL を 1 つの文字列にして、重複を除けるようにします（DNS 解決も Network もない純粋な関数です）。

- `http` / `https` 以外、User 情報（`user:pass@`）、空白・制御文字・バックスラッシュ、不正な Port、Host が `a-z0-9-` と `.` だけで作れない場合（IPv6、`_`、非 ASCII の Host）は `InvalidLocatorError`。
- Scheme と Host は小文字にし、Host 末尾の `.` を 1 つ取り、既定の Port（http 80、https 443）と Fragment を外し、空の Path を `/` にします。
- Path と Query の `%xx` は大文字にし、非 ASCII の文字は UTF-8 の `%XX` にします。
- Query は `&` で分け、追跡用（`utm_*`、`fbclid`、`gclid` など）と Credential 用（`access_token`、`token`、`api_key`、`sig` など）の Parameter を除き、`(名前, 値)` の順に並べます。除く名前の一覧は `locator.py` の定数です。名前は Percent-decode（最大 4 回）してから比べます（`%61ccess_token` も除きます）。decode した名前に `&`、`;`、`=`、`#` が入るもの（`%26access_token` など、先に decode する Parser では別の Parameter になる）は、名前として成り立たないので丸ごと除きます。Credential の一覧は Best effort で、Path に入った Credential は判別できません。
- Path の Dot Segment、末尾の `/`、`www.`、`http` と `https` の違いは正規化しません。そのため、これらだけが違う URL は別の Source として扱います。
- 正規化の結果は 2048 文字以下で、もう一度かけても同じ結果になります。
- 例外の文言に URL は入りません。

### Broker の動作

`ResearchBroker(registry, preflight=gate).gather(request, preflight_input=...)` は次のとおり動きます（`preflight` が無く `unfiltered=True` でもない Broker の `gather` は、次の手順に入る前に `PreflightRequiredError` で拒否し、Provider を 1 つも呼びません。[Research Privacy Filter](#research-privacy-filter)）。

1. `request.kinds` に合う Provider を Registry の順序（`ProviderKind` の宣言順、次に名前順。登録順には依存しない）で選びます。
   `ResearchBroker(registry, preflight=...)` で pre-flight を設定した場合は、ここで、どの Provider も呼ぶ前に `preflight.preflight(request, kinds, preflight_input)` が走り、返された Request が以降の全ての段階で使われます（拒否は例外として `gather` から出て、Provider は呼ばれません。詳しくは [Research Privacy Filter](#research-privacy-filter)）。`unfiltered=True` の Broker（pre-flight が無い）では、この段階は何もせず、Query はそのまま Provider へ渡ります。
2. **全 Provider を並行**で実行します。各 Provider の制限時間は、登録時の `timeout_seconds`（既定 10 秒、最大 120 秒）と、全体の Budget の残りの小さい方です。時間切れの Provider は Cancel し、完全に終わるまで待ってから `timeout` として報告します。`gather` が返るとき、起動した Task は残りません。
3. Provider の例外は Provider ごとに隔離します。他の Provider の結果は失われません。`gather` を Cancel した場合は全 Provider を Cancel して `CancelledError` を伝えます。
   **`await` の最中の Cancel と、同期で動く Adapter の Code の例外は区別します。** `Task.cancel()` は `await` の地点でしか届きません。`provider.search` を読んで呼ぶ部分（Property、`__getattribute__` など）と、`published_at` の `tzinfo.utcoffset` は `await` を挟まない同期の Code なので、そこが `CancelledError`、`KeyboardInterrupt`、`SystemExit`、`GeneratorExit` などの `BaseException` を出しても、それは Task の Cancel ではなく Adapter 自身の失敗です。前者は `internal_error`、後者は `invalid_response` として報告し、他の Provider の結果を残します（`gather` / `fetch` は Cancel されません）。`await` の最中に届いた Cancel と Timeout は、これまでどおり握りつぶさず伝えます。
   **例外を出さずに Cancel だけを要求する Code も同じです。** 同期の Code が `asyncio.current_task().cancel()` を呼んでから普通に値を返す（`__getattribute__` が Method を返す、`tzinfo.utcoffset` が Offset を返す）と、何も出ませんが、要求は Task に残り、次の `await`（か Task の終わり）で `gather` 全体を Cancel して、成功した他の Provider の結果を失わせます。Broker は同期の窓（`provider.search` / `fetch` を読んで呼ぶ部分と、1 つの Provider の Response の検証）の前後で `Task.cancelling()` を比べ、増えた分だけ `Task.uncancel()` で取り消して、その Provider を Adapter の失敗（前者は `internal_error`、後者は `invalid_response`。Log の `exception_type` は `adapter_error`）にします。呼び出した Coroutine は `await` せずに閉じるので、Provider の Code は動きません。窓の前からあった Cancel（呼び出し元自身の `cancel()`）は残り、`await` の地点で届きます。限界は Decision 0012 の 10 に書いたとおりです（数が 1 以上で Cancel が未着の Task では印を消せない）。`ProviderRegistry.register` / `validate_provider` の窓も同じ Guard で保護します（「Adapter の属性の読み取り」）。
4. Response は Provider ごとに全体を検証します（`list` / `tuple` そのもの、件数が `limit` 以下、全要素が `ProviderHit` で **Field の値も正しい**、全 URL が正規化できる）。1 つでも違反があれば、その Provider の結果は全て捨てて `invalid_response` にします。Field の検証は下の「Constructor を通らない Hit と Document」のとおりです。
   **Container 自体も Adapter の Code を動かしません。** `list` / `tuple` の Subclass（と、`__class__` で `list` を名乗る Object）は、`__len__`、`__iter__`、`__getitem__` を Adapter が上書きでき、Broker の中で例外を出したり、長さを偽って `limit` を超えさせたりできます。そのため Class は `type(x) is list`（または `tuple`）で確かめ（`isinstance` は `__class__` を Object に尋ねます）、Subclass は Hook を一切呼ばずに `invalid_response` にします。
5. Provider の結果を交互に並べ（各 Provider の 1 位、2 位、…）、正規化した URL で重複を除いて（最初の 1 件を残し、どれか 1 つでも Private なら `private_source` を True にする）、`max_results` 件までにします。
6. `errors` は Registry の順序です（完了順ではありません）。

**Constructor を通らない Hit と Document。** `isinstance(x, ProviderHit)` は Class しか証明しません。`object.__setattr__` で作った Object、Constructor が Slot を設定しない Subclass、`text` が `str` でない Object、上限を超える文字列、UTC で表せない `published_at` も `ProviderHit` の Instance です。
そのため `normalize_hits`（`gather` の経路）と `fetch` は、受け取った Object の Field を全て 1 度だけ読み直し、`ProviderHit` / `ProviderDocument` の Constructor と同じ規則で検証し直します（`revalidate_hit` / `revalidate_document`）。以後の処理は、その検証済みの複製だけを使います。
- Field は `ProviderHit` 自身の Slot から直接読みます。Subclass の Property や `__getattribute__` は呼びません（呼ぶと、任意の例外や、読むたびに変わる値を許すため）。Subclass 自体は使えますが、Property だけで Field を返し Slot を設定しない Subclass は不正な Response です。
- `str` の Subclass は、`__len__` や `encode` を呼ばずに通常の `str` へ複製してから検証します（長さを偽れません）。`source_type` は `SourceType` そのもの、`private_source` は `bool` そのものだけを受け付けます（`__class__` を偽る Object は不正）。
- `published_at` は `None` か、UTC に変換できる Timezone つきの `datetime` だけです。まず標準の `datetime` の Method で Field を通常の `datetime` へ複製し（`datetime.astimezone` は途中の値を Subclass 自身の Constructor で作るため、複製せずに呼ぶと Adapter の Code が動きます）、その複製を UTC へ変換して、通常の UTC の `datetime` にします。変換は `astimezone` ではなく、1 回目に読んだ `utcoffset` の値で行い、2 回目の読み取りが 1 回目と違う `tzinfo`（`+01:00` の次に `+02:00` を返すなど、呼び出しごとに答えが変わるもの）は不正な Response です（1 回目の検査と 2 回目の変換で別の Offset が使われ、時刻が黙って 1 時間ずれるのを防ぎます。`tests/test_research_published_offset.py`）。動くのは Adapter の `tzinfo.utcoffset` だけで、それが出した例外は、`asyncio.CancelledError`、`KeyboardInterrupt`、`SystemExit`、`GeneratorExit` を含む `BaseException` の全てが不正な Response です（同期の Code に Task の Cancel は届かないため。[Decision 0012](../../docs/decisions/0012-research-provider-adapter-policy.md) の 10）。`utcoffset` が `asyncio.current_task().cancel()` を呼んで Offset を返す場合も同じで、Broker が Response の検証の前後で `Task.cancelling()` を比べ、増えた分を `Task.uncancel()` で取り消して、`invalid_response` にします。
- 違反は全て `InvalidProviderResponseError`（固定の文言。値も例外の文言も含みません）になり、`gather` はその Provider を `invalid_response` にして他の Provider の結果を残します。`fetch` は `errors` に `invalid_response` を 1 件返します。例外は呼び出し元へ出ません。
- Test: `tests/test_research_normalize.py` の `test_a_timezone_that_raises_a_base_exception_is_an_invalid_response`（5 種類の `BaseException` を `utcoffset` の 1 回目と 2 回目の読み取りで出す）と `test_a_datetime_subclass_constructor_never_runs`、`tests/test_research_broker.py` の `SynchronousHookBaseExceptionTest`（`gather` / `fetch` が `invalid_response` / `internal_error` を返し他の Provider の結果を残すことと、`await` の最中の Cancel が `gather` / `fetch` へ伝わること）、`SynchronousHookCancelRequestTest`（`__getattribute__` と `utcoffset` が現在の Task を Cancel して普通に値を返す場合に、`gather` で他の Provider の結果が残り、`fetch` が `internal_error` / `invalid_response` を返し、Task に要求が残らないこと。窓の前からあった要求は残ること、本物の Cancel と Timeout はこれまでどおり効くこと）と `CancelGuardTest`（取り消す数、前からある要求、Task の外）。

失敗は閉じた `ResearchErrorCode` の値としてだけ報告します。

| Code | 意味 |
| --- | --- |
| `timeout` | Provider または全体の Budget の時間切れ。Provider 自身が `TimeoutError` を出した場合も含む |
| `rate_limited` / `unavailable` / `not_found` / `internal_error` | Provider が `ProviderFailure` で報告した値。`internal_error` は、`ProviderFailure` 以外の全ての例外にも使う |
| `invalid_response` | Interface の違反（型、件数、URL、Field の値） |

**例外の文言は Code にも Result にも Log にも入りません。** Log は Provider 1 つの失敗ごとに WARNING を 1 行（Provider の ID、種類、Code、`exception_type`）出し、Query と URL は出しません。
**`exception_type` は固定の分類で、Adapter が決められる文字列は入りません。** Adapter が上げた例外の Class 名は Adapter のデータです（`type("access_token=SECRET\nforged", (Exception,), {})()` のように、Credential や、次の Log 行を偽造する改行を入れられます。`__name__` の読み方を変えても、実際の名前は Adapter が決めています）。そのため Log に出すのは、`type(error)` が**次の Class そのもの**（`is` で照合。名前が同じ Class、Subclass は含まない）のときだけ、その Class 名です。1 つは Python 組み込みの例外（`RuntimeError`、`ValueError`、`OSError` とその Subclass の `ConnectionRefusedError`、`TimeoutError`、`ExceptionGroup` など）、もう 1 つはこの Package の例外（`ProviderFailure`、`InvalidProviderResponseError` など）で、一覧は `broker.py` の `LOGGED_EXCEPTION_TYPES` です。それ以外の全て（Adapter が定義した Class、組み込みの Subclass、名前だけ似せた Class を含む）は固定の `adapter_error` です。名前を切り詰めたり無害化したりして出すことはしません。Adapter が独自の例外で `RATE_LIMITED` などを伝えたいときは `ProviderFailure` を上げます（`code` は別に Log に出ます）。**限界:** 組み込み以外の Library の例外（`httpx.ConnectError` など）は `adapter_error` になり、型では区別できません。区別が要るときは Adapter が `ProviderFailure` へ変えます。
`ProviderFailure.code` を書き換えて文字列にしても、`internal_error` になります。
**失敗の分類も Adapter の Code を動かしません。** Adapter が上げた例外は、`ProviderFailure` の Subclass が `code` の Property、`__getattribute__`、`__class__`、Metaclass の `__name__` を上書きして、例外を出したり読むたびに違う値を返したりできます。それが `_call_provider` の Handler から漏れると `TaskGroup` が中断し、他の Provider の成功した結果も失われます。そのため `code` は `ProviderFailure` 自身の Slot（`ProviderFailure.code`）から 1 度だけ読み（Constructor も同じ Slot へ書きます）、Class は `type()` と `issubclass` で確かめ、`ResearchErrorCode` そのものでない値、Slot が未設定（Subclass の Constructor が `super().__init__` を呼ばない）の場合は `internal_error` にします。ログの `exception_type` も Adapter の Code を動かしません（`type()` で Class を得て `id` で一覧を引くので、Metaclass の `__getattribute__`、`__name__`、`__hash__`、`__eq__` などは呼ばれません）。`classify_failure` と `log_type_name` は例外を出しません。

Test: `tests/test_research_broker.py` の `LoggedExceptionTypeTest`（Credential・改行・制御文字・10 万文字・非 ASCII・書式指定子・組み込みや `ProviderFailure` を名乗る Class・`__name__` / `__qualname__` / `__module__` の上書き・作成後の改名・Metaclass の Hook を持つ例外が、`gather` と `fetch` で固定の `adapter_error` の 1 行になること、一覧の Class だけが名前で出ること、Subclass は出ないこと、Hook が動かないこと）。

`fetch(source, time_budget_seconds=30)` は、以前の結果の `SourceMetadata` から、同じ Provider の `fetch` を、`gather` と同じ隔離・Timeout・Log の規則で呼びます。制限時間は `min(登録時の timeout_seconds, time_budget_seconds)` です。Provider が登録から外れている（または種類が違う）場合は `unavailable` です。`ProviderDocument` でない Response と、Field が不正な `ProviderDocument`（上の「Constructor を通らない Hit と Document」）は `invalid_response` です。結果は 1 件の `ResearchItem`（`retrieved_at` は取得時、`private_source` は Source と文書のどちらかが True なら True）か、`errors` の 1 件です。

### Security と Privacy

- `network` Capability の確認は、この層の呼び出し元（Tool Broker、PAW-031）の責任です。この層は認可の判断も Network の Access もしません。
- どの Host へ接続してよいか（SSRF、Private Address、`robots.txt`）は、具体的な Adapter と Network Policy の責任です。`canonicalize_locator` は名前を解決しません。
- Query の最小化と Secret の除去は、Privacy Filter（PAW-053、[Research Privacy Filter](#research-privacy-filter)）が、pre-flight として行います。`private_source` は、以前の結果を Context の Piece にする `context_pieces_from_items` が使います。pre-flight を設定しない Broker の `gather` は `PreflightRequiredError` で拒否します（Fail closed）。Query をそのまま Provider へ渡すのは、`unfiltered=True` を明示した Broker だけです。
- 全ての入力（Query、件数、文字数、Provider 数）に上限があります。Registry は 32 Provider までです。

#### 各 Adapter の受け入れ条件

[Decision 0012](../../docs/decisions/0012-research-provider-adapter-policy.md) の承認時の決定により、次の責務は Broker ではなく個々の Adapter と呼び出し元（Tool Broker）にあります。
Direct Web、Docs、GitHub、OpenCode などの Adapter の Issue は、受け入れ条件に次を明記します（現在の [Implementation Backlog](../../docs/IMPLEMENTATION_BACKLOG.md) には、個別の Adapter の Issue はまだありません）。

- [ ] `network` Capability を、呼び出し元（Tool Broker、PAW-031）が確認してから Adapter を呼ぶ（Adapter を直接呼ぶ経路を作らない）。
- [ ] SSRF 対策（Private Address、Loopback、Link-local、Cloud の Metadata Address などへの接続の拒否。Redirect の先も同じ）。
- [ ] 名前解決の後の接続先の検査（DNS Rebinding への対策。検査した Address へ接続する）。`canonicalize_locator` は名前を解決しません。
- [ ] `robots.txt` の遵守（該当する Adapter だけ）。
- [ ] Timeout と Cancel に応じる非同期の実装（Broker の Timeout は協調的です）。
- [ ] Response は `ProviderHit` / `ProviderDocument` に変換し、外部の Library の例外は `ProviderFailure` に分類してから返す。
- [ ] License と `robots.txt` は `SourceMetadata` に含めない（必要になったときに、Decision を経て追加する）。

### 実装の由来と制約

- `locator.py` と `normalize.py` は、Local の Qwen3-Coder（30B-A3B）が最初の実装を書き、テストにも合格しました。
  しかし、レビューで、テストが見逃す不具合が見つかったため、本体は Claude が書き直しています（書き直し前の本体は残っていません）。
  見つかった不具合は、`%` の直後の非 ASCII を変換しない、`?é=` の `=` を落とす、KELVIN SIGN が ASCII の Host になる、入力の長さを最後に検査するため 20 MB の入力の拒否に数秒かかる、例外の Context に入力が残る、`hasattr` による偽の Hit の受理、広すぎる `except` です。
- `registry.py` と `broker.py` は、Local Model が仕様どおりに実装できなかったため、仕様を書いた側の参照実装を整えたものです。
- Timeout は協調的です。Adapter が Cancel を無視する、または Event Loop を止める同期処理をする場合、Broker は止められません。
- 実装が選んだ方針（**[Decision 0012](../../docs/decisions/0012-research-provider-adapter-policy.md) は 2026-09-25 に Human が承認しました**。変える場合は新しい Decision から `Supersedes` します）:
  1. License と `robots.txt` の項目は、要件に定義がないため `SourceMetadata` にありません。
  2. 不正な Hit が 1 つでもあると、その Provider の Response 全体を `invalid_response` にします（Adapter の不具合を隠さないため）。Constructor を通らずに作られた Hit / Document は、Field を読み直して検証し、Subclass の Property は使いません。Response の Container は `list` / `tuple` そのものだけで、Subclass は Hook を呼ばずに不正とします。`ProviderFailure` の分類も Subclass の Hook を呼びません（Adapter の Code を Broker の中で動かさないため）。
  3. 複数 Provider の結果は交互に並べ、正規化した URL の最初の 1 件を残します（要件に統合の規則がありません）。
  4. Credential 用の Query Parameter の一覧は Best effort です。
  5. IPv6 と非 ASCII の Host は拒否し、名前解決はしません。`network` Capability、SSRF、`robots.txt` は呼び出し元（Tool Broker、PAW-031）と個々の Adapter の責任です。
  6. Provider の名前は正規化せず（look-alike は拒否）、`str` の Subclass は厳密な `str` の写しにして保持します。Subclass を拒否する案は採っていません（`StrEnum` の要素を名前にできるため）。
  7. 同期で動く Adapter の Code（`published_at` の `tzinfo`、`provider.search` を読んで呼ぶ部分）が出した `BaseException` は、`CancelledError`、`KeyboardInterrupt`、`SystemExit` を含めて Adapter の失敗として報告します。同期の Code に Task の Cancel は届かないためです。代償として、その数マイクロ秒の間に Signal で本物の `KeyboardInterrupt` が届くと、それも `invalid_response` になり、握りつぶされます。例外を出さずに `asyncio.current_task().cancel()` を呼んで値を返す同期の Code は、`Task.cancelling()` の増加を `Task.uncancel()` で取り消して、同じく Adapter の失敗にします（数が 1 以上で Cancel が未着の Task では `uncancel()` が印を消せない、という限界があります。登録の窓も同じ扱いです）。**限界:** Adapter の非同期の Code（`await` の最中）が自分で出した `CancelledError` や自分で呼んだ `Task.cancel()` は、Task の Cancel と区別せず、これまでどおり `gather` へ伝わります（`await` の最中は本物の Cancel と数の増加で区別できないため、区別する案は Decision 0012 では決めず、必要になったときに別の Decision で決めます）。

### Test

`apps/backend/tests/test_research_*.py` です。標準 `unittest` だけで、DB も Network も使いません。
Timeout の Test は、永遠に待つ Provider を 0.3 秒で打ち切り、成功する Provider は即座に答える構成です（所要時間を厳密には検査せず、30 秒の Guard で CI の停止を防ぎます）。

## Research Privacy Filter

[PAW-053](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/45) で実装した、外部の検索へ送る Query を最小化し、送信を Audit する層です（`paw_backend/research/privacy/`）。
設計は [要件](../../REQUIREMENTS.md)の「Web Research / Knowledge Layer」の Privacy に従い、数値と規則は [Decision 0010](../../docs/decisions/0010-research-privacy-filter-policy.md)（Approved。2026-09-25 に Human が承認）で決めています。数値は暫定値として承認されたもので、変更できます。
**永続の Audit Sink は接続済みです**（Issue [#87](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/87)、Migration `0087`。[Audit の永続化](#audit-の永続化issue-87)）。
**2026-09-26 の追記（#87）: Decision 0010 の承認時の条件（永続の Audit Sink の接続）が満たされました。** 条件は「永続の Audit Sink が接続されるまで、Private 由来の Context を Research へ自動で入れる設計を有効にしない」でした。Sink は接続済みで（`build_research_broker` / `build_privacy_gate`）、その方式（`audit_events` への JSONB 列 `details`、CHECK 制約、`NOT VALID`、`downgrade` が `details` を破棄すること、拒否した要求を Audit しないこと、`actor_id` を持たないこと）は [Decision 0023](../../docs/decisions/0023-audit-events-details-for-external-send.md)（Approved、2026-09-26）で Human が承認しました。そのため、Private 由来の Context を Research へ自動で入れる設計は、**`build_research_broker`（または `build_privacy_gate`）で作った Broker を通す場合に限り**、その設計を所有する呼び出し側（Research を呼ぶ Issue）が有効にできます（下の「許可されること・まだ許可されないこと」）。この Repository のコードは、まだ有効にしていません。この追記は、承認済みの Decision 0010 を書き換えるものではなく、条件が満たされたことの記録です。
**Provider には依存しません。** HTTP の Endpoint はありません。永続化する Store は、Authorizer の `audit_events` Table だけです（新しい Table はなく、Migration `0087` はその Table に列を 1 つ足します）。

Main Agent（または Research Worker）は、書いた Query の**下書き**と、その下書きの元になった Context（各 Piece に `ContextLabel` を付けたもの）を Gate に渡します。
Gate は、外へ出してよい `MinimizedQuery` を返すか、`PrivacyRefusal` で拒否します。

| Module | 内容 |
| --- | --- |
| `contract.py` | `ContextLabel`、`ContextPiece`、`PrivacyInput`、`MinimizedQuery`、`ExternalSendRecord`、`WithheldCounts`、`RefusalReason` / `PrivacyRefusal`、`ExternalSendAudit`（Protocol）、`InMemoryExternalSendAudit`、上限の定数 |
| `rules.py` | 最小化の規則（小さな純粋関数）。正規化、写しの検出、Credential の除去、抽象化の規則、切り詰め、Fingerprint |
| `gate.py` | `PrivacyGate`: 入力の検証、Default deny、規則を呼ぶ順序、Rule とは別の最終検査、Audit してから返す |
| `audit.py` | `PostgresExternalSendAudit`（Record を `audit_events` へ 1 行追記する Sink）、`external_send_event`（Record → 行の変換。I/O なし）（#87） |
| `factory.py` | `build_privacy_gate` / `build_research_broker`: 永続の Sink をつないだ Gate と Broker の**本番の構築経路**（#87） |

### Context のラベル

| `ContextLabel` | 意味 | Query に入ってよいか |
| --- | --- | --- |
| `PUBLIC` | Public な文書、Web の結果 | 入ってよい（Gate は書き換えない） |
| `PRIVATE_SOURCE` | Private な Repository・File の本文 | 写しは入らない |
| `PRIVATE_MEMORY` | User の Private Memory | 写しは入らない |
| `RAW_CONVERSATION` | 会話の Raw Text | 写しは入らない |
| `SECRET` | Credential、Token、Password、Key | 写しは（4 文字以上でも）入らない |

ラベルは、出所を知っている Backend のコードが付けます。LLM や Client の申告、Text の中身から推測することはしません。
`context_pieces_from_items` は、以前の Research の結果（`ResearchItem`）を、`private_source` が True なら `PRIVATE_SOURCE`（本文と、あれば Title）、False なら `PUBLIC` の Piece にします。

### Query が外へ出るまで

`PrivacyGate.minimize(draft, context)` は、次の順に処理します（正確な定義は `rules.py` の Docstring）。

1. **拒否の判定**（Text を読む前）: Context に `ContextPiece` でないもの（ラベルの無い文字列など）があれば `unclassified_context`。Draft が 2,000 文字を超えれば `draft_too_long`。Context が 32 個、または合計 400,000 文字（1 個は 200,000 文字）を超えれば `context_too_large`。**文字数の上限は 2 通りに数えます**: 書かれたままの文字数（早い段階の安価な拒否）と、NFKC と完全な Case folding をかけたあとの文字数（`gate.folded_length` = `len(unicodedata.normalize("NFKC", text).casefold())`）です。どちらかが上限を超えれば拒否します。NFKC は 1 文字を最大 18 文字（U+FDFA）に増やせるので、書かれたままの上限（400,000 文字）の範囲でも、展開後は 700 万文字を超え、正規化と窓の集合（`find_copied_spans`）が Event Loop の上で 1 秒を超える時間と数百 MB のメモリを使えたためです（開発機で測った例: U+FDFA 200,000 文字の Piece 1 個で、正規化に約 0.35 秒、窓の集合に約 0.2 秒、最大 RSS 約 360 MB。Piece は 2 個まで作れます）。Folding 後の形は、写しの検出と最終検査が比べる形です。上限の数値は変えていません（Draft 2,000、1 個 200,000、合計 400,000 を、展開後の文字数にも当てます）。Piece は 1 個ずつ測り、超えた時点で止めるので、展開する Context は、`rules.py` が 1 文字も正規化・比較しないうちに拒否されます（最悪でも、200,000 文字までの 1 Piece に NFKC を 1 回かける分の時間とメモリです）。数える対象は全ての Label の Piece です（`PUBLIC` の Text は読みませんが、規則を 1 つにするため数えます）。`ß`（`ss`）のように Case folding で増える文字も数えるので、書かれたままでは上限内の Draft や Piece が、展開後に上限を超えて拒否されることがあります（Decision 0010 の承認後の訂正）。
2. **正規化**: NFKC、制御文字・ゼロ幅文字の除去、空白の圧縮（`normalize_text`）。
3. **Credential の除去**（`strip_credentials`）: PAW-031 の `redact_text` が認識するものを、Draft に書かれたままの形で、**最初に**消します。Text を切る処理（手順 4）を先に走らせると、Credential が断片（`ghp_ABCDEF` と `abcdefghij` など）に切られて、この規則も最終検査も認識できなくなり、断片が外へ出るためです（`ghp_` + 36 文字の GitHub Token が、Private な Context と 16 文字を共有しただけで送られていました）。Credential と同じ文字列の `SECRET` の Piece があっても、Credential として先に消えるので、その Piece は「写しがあった」とは数えません（`credentials_removed` に数えます）。
4. **写しの除去**: `PUBLIC` 以外の Piece ごとに、Draft の中で Piece にもある 16 文字以上（`SECRET` は 4 文字以上。Piece がそれより短ければ Piece の長さ）の連続を、大文字小文字を無視して検出し、全部消します（`find_copied_spans`）。大文字小文字の無視は、Unicode の**完全な Case folding**（`str.casefold`）です。`ß` と `SS`（`ẞ` も）、`İ` と `i` + 結合文字の点（U+0307）、語末の `ς` と `σ` は同じとみなします（`lower()` では一致しません）。窓の長さは Folding 後の文字数で数えます（`ß` は 2 文字）。消す範囲は Draft の**元の文字**の位置で、`ß` のように 1 文字が複数の文字に展開される文字は、一部だけ一致しても、その文字全体を消します。消した場所は空白にし、前後の語が連結することはありません。
   **ただし、消す範囲が、手順 6 の抽象化の規則が書き換える語（Path、Private Host、IP Address、ID、URL、E-mail、長い Token、Version）に触れるときは、その語の全体を消します。** 語の一部だけを切ると、その語を丸ごと消すはずだった規則が語を認識できなくなり、断片が残るためです（Private な Path `/srv/billing/secret-plan-2026.md` の途中の 17 文字だけが Context と共通だと、`an-2026.md` が残っていました。UUID の `123e4567-` と、Private Host の `printer-` も同じでした）。どの規則も書き換えない語（普通の単語）は、これまでどおり写しの部分だけを消します。語は、空白で区切られた 1 続きの文字です。
5. **Credential の再確認**: 手順 4 で Text が変わったときは、`strip_credentials` をもう一度かけます。写しを消すと、隣の文字に隠れていた Credential（`abcdefghijklmnopsk-…` の `abcdefghijklmnop` を消すと `sk-…` が現れる）が見えるようになるためです。
6. **抽象化**（URL → E-mail → File Path → Private Host → ID → 長い Token → Version の順）: 内容は次の表のとおりです。手順 5 と、この手順の各規則のあと、`redact_text` が見つける Credential の数が、その手順の前より**増えて**いれば、直ちに `credential_remains` で拒否します。規則が Credential を作ってしまうと、後の規則がそれを断片に切って、最終検査から隠せるためです。
7. **切り詰め**: 256 文字を超えたら、語の区切りで切ります（`truncated`）。
8. **最終検査**（`rules.py` を使わない）: 単語の文字が 1 つもなければ `empty_query`。`redact_text` が Credential を見つければ `credential_remains`。`PUBLIC` 以外の Piece の全文、または `SECRET` の 4 文字以上の単語が残っていれば `private_text_remains`（NFKC、制御文字・ゼロ幅文字の除去のあと、`rules.py` とは別に `str.casefold` で比べます。`rules.py` と同じ完全な Case folding です）。Rule に不具合があっても、Private な Text は外へ出ません。

| 抽象化の規則 | 内容 |
| --- | --- |
| `abstract_urls` | URL を Host だけにする。Host が Private（IP、`localhost`、Dot の無い名前、末尾が `local` `internal` `corp` など）なら消す |
| `abstract_emails` | E-mail Address を消す |
| `abstract_paths` | `/`、`~/`、`./`、`../`、ドライブ、UNC で始まる語と、区切りを 2 つ以上含む語を消す |
| `abstract_hosts` | Private な Host・IP の語を消す。Port、Path、User 情報（`admin@10.0.0.5`）、IPv6 の `[...]` と Zone ID（`[fe80::1%eth0]:8080`）、`[]` の無い IPv6（`fe80::1%eth0`。`fd00::`、`2001:db8::` のように `::` で終わる圧縮形も、後ろに句読点（`.` `,` `)` など）が付いていても消す）、IPv6 の Network（CIDR 形式。`fd12:3456:789a::/48`、`fe80::1%eth0/64`、`[fd12::/48]`）、末尾の Dot の付いた絶対名（`db.internal.:5432`）を含む。判定の前に、User 情報、Port、Path、`[]`、Zone ID、末尾の Dot を取り除く。`%` を含む名前（Zone ID の付いた名前 `db.internal%eth0`、`1.2.3.4%eth0`、`%` 符号化を含む名前 `db.%69nternal`、`db%2einternal`）も、`is_private_host` が Private とみなすので消す（下の「制限と未確認の点」）。Dot の無い名前は単語と区別できないので残す |
| `abstract_ids` | UUID、Credential Handle、12 桁以上の 16 進数、5 桁以上の数字を消す（小数は残す） |
| `drop_opaque_tokens` | 40 文字以上の Base64 風の連続を消す |
| `generalize_versions` | `3.13.15` を `3.13` にする |

例: `explain <Private な Note の 1 文> in stripe at /srv/billing/app.py` は `explain in stripe at` になります。

### Audit

`PrivacyGate.authorize(...)`（`ResearchBroker` は pre-flight として呼ぶ）は、`minimize` のあと、`ExternalSendRecord` を `ExternalSendAudit.record` へ渡し、**受理されてから** Query を返します。

| Record の項目 | 内容 |
| --- | --- |
| `recorded_at` | 送ってよいと判断した時刻（UTC） |
| `project_id` | Project の UUID |
| `query_fingerprint` / `query_chars` | Query の SHA-256（`sha256:` + 64 桁の 16 進数）と文字数 |
| `provider_kinds` | 実際に Query を送る Provider の種類（`ProviderKind` の順） |
| `withheld` | Label ごとの、Query から外した Piece の数 |
| `credentials_removed` / `pieces_matched` / `abstractions` | 除いた Credential の数、写しがあった Piece の数、抽象化した数 |
| `truncated` | 長さの上限で切ったか |

Record は Query の本文、消した文字列、Context の本文を**持ちません**（Field 自体がありません）。`ContextPiece` の本文は `repr` にも出ません。
Sink が例外を出す、5 秒（既定）以内に終わらない、満杯である場合は、`audit_failed` で拒否し、送りません。ログには例外の型を 1 行（WARNING）だけ出しますが、それは**固定の分類**で、Sink が決められる文字列は入りません。Sink が上げた例外の Class 名は Sink のデータです（`type("access_token=SECRET\nforged", (Exception,), {})()` のように、Credential や、次の Log 行を偽造する改行を入れられ、Metaclass の `__name__` や `__getattribute__` を上書きして、名前を読む処理そのものを例外にもできます）。そのため Gate は `type(error)` が組み込みの例外、またはこの Package の例外の Class **そのもの**（`is` で照合。Subclass や名前だけ似せた Class は含まない）のときだけその Class 名（`RuntimeError`、時間切れの `TimeoutError` など）を出し、それ以外は固定の `adapter_error` にします。これは Provider Broker の `log_type_name`（「例外の文言は Code にも Result にも Log にも入りません」の節。一覧は `broker.py` の `LOGGED_EXCEPTION_TYPES`）をそのまま使っており、Class の属性は 1 つも読まず、`id` で一覧を引くので、Metaclass の Hook（`__getattribute__`、`__name__`、`__hash__`、`__eq__`）は呼ばれず、どんな Class の例外でも拒否は `audit_failed` のままです。組み込み以外の Library の例外（DB Driver の例外など）は `adapter_error` になり、型では区別できません。
Record は「送ってよいと判断した」記録で、Provider が答えたかは含みません。拒否した要求は Record を作りません。
保存先は、Test では `InMemoryExternalSendAudit`（最大 1,000 件）、本番では `PostgresExternalSendAudit`（次の節）です。

#### Audit の永続化（Issue #87）

`PostgresExternalSendAudit(database, timeout_seconds=5.0)`（`audit.py`）は、Gate が渡す `ExternalSendRecord` を、Authorizer と同じ追記専用の `audit_events` Table（PAW-025）へ 1 行として書きます。**Query の本文は、どの列にも入りません。**

| 列 | 値 |
| --- | --- |
| `action` / `reason` / `decision` | `research.external_send` / `send_authorized` / `allow`（拒否した要求は Record を作らないので、`deny` の行はありません） |
| `resource_kind` / `resource_id` | `research_query` / なし |
| `project_id` | Record の Project |
| `actor_role` / `actor_id` | `system`（Backend が判断する。Record には User がない）/ なし |
| `occurred_at` / `recorded_at` | Gate の時計（送ってよいと判断した時刻）/ Database の時計（Trigger） |
| `id` / `correlation_id` | 新しい UUID（Gate は Request の `correlation_id` を持たないので、送信ごとに 1 つ） |
| `details`（JSONB） | `query_fingerprint`（`sha256:` と 64 桁の 16 進数）、`query_chars`、`provider_kinds`（`web` `docs` `github` `opencode` のうち送った種類、`ProviderKind` の順）、`withheld`（Label ごとに外した Piece の数）、`credentials_removed`、`pieces_matched`、`abstractions`、`truncated` |

- **Query の SHA-256 は、Provider が受け取る最小化済みの Query の SHA-256 です**（`MinimizedQuery.fingerprint`）。塩なしなので、Query が Public な内容になっていることが前提です（上の「制限と未確認の点」）。Test は、Provider が実際に受け取った Query の SHA-256 と行の値が一致すること、Database 自身が `sha256()` で再計算した値とも一致することを確かめます。
- **本文が入らないことは、3 つの層で守ります。** (1) `ExternalSendRecord` に本文の Field がありません。(2) `external_send_event` は、Record が作られた後に書き換えられていないか（`object.__setattr__`）、`str` / `int` の Subclass でないか、Slot が消えていないかを、Field ごとに型と形（`sha256:` + 64 桁の小文字の 16 進数、範囲内の整数、`ProviderKind` の Member、`bool`）で確かめ直し、**新しい**プレーンな値（`str` `int` `bool` `list` `dict`）だけで `details` を作ります。合わなければ Database に触れる前に `TypeError` / `ValueError`（固定の文言。値は含まない）です。(3) Migration `0087` の CHECK 制約 `ck_audit_events_external_send_details` が、`research.external_send` の行に、決まった 8 つの Key（`withheld` の中は 4 つ）と値の形（指紋は `sha256:` と 64 桁の小文字の 16 進数ちょうど、数は Record の上限の範囲内の整数（`query_chars` は 1〜256、Piece の数は 0〜32、`credentials_removed` と `abstractions` は 0〜1,000,000。数字だけ）、Boolean、`provider_kinds` は `ProviderKind` の値（`web` `docs` `github` `opencode`）だけの 1〜4 個の配列）以外を許しません。`ProviderKind` 以外の Token（Credential や Query の断片）は、Provider の種類として入りません。**Provider の種類を足す（`ProviderKind` に値を足す）には、新しい Migration が要ります**（足さないと、その種類への送信は全て記録できず拒否されます。`tests/test_privacy_audit_schema.py` が、Enum と CHECK の食い違いを検出します）。Key の追加も、Query を入れる場所になる Fingerprint の別の書式も、Application の Role からも拒否されます。**`details` を持てるのは、登録された `action` だけです**（`ck_audit_events_details_registered`: `details` は NULL か、`action` が登録簿（今は `research.external_send` だけ）にあり、JSON の Object で 2,048 Byte 以内）。それ以外の `action`（既存の Capability の値、`tool.*`、`owner.*`、存在しない名前を含む全て）の行は、`details` が NULL でなければ拒否されます。INSERT できる Role の Bug や侵害が、別の `action` の行に本文を残すことはできません。
- **Fail closed です。** 書き込みは `Database.execute_abortable`（`PostgresAuditSink` と同じ、Pool を使わない 1 文専用の中断可能な接続）で、`timeout_seconds`（既定は Gate の既定と同じ 5 秒）で**接続の Socket を閉じて**止めます。接続の枠の待ちと実行は 1 つの期限を共有し、同時に動く書き込み（専用接続）は `PAW_DATABASE_POOL_SIZE` を超えません（枠は Query の Task が実際に終わるまで保持します）。書けない、時間切れ、権限がない、接続できない、Database が停止中は、いずれも例外になり、Gate が `audit_failed` で拒否して **Provider を 1 つも呼びません**。Gate の時間切れがそのまま書き込みの Cancel になり、Cancel は握りつぶしません。
- **打ち切られた書き込みは Commit されたか分かりません。** Gate が拒否したのに行が残ることがあります（「承認済み」と書かれた行があるのに、送っていない）。逆（送ったのに行がない）は起きません: 行が確認される前に Query は返りません。
- **本番の構築経路は `factory.py` です。** `build_research_broker(registry, database, audit_timeout_seconds=5.0, clock=None)` は、Gate と Sink に**同じ期限**を渡し、`ResearchBroker(registry, preflight=gate)` を返します（`unfiltered` ではありません）。`build_privacy_gate(database, ...)` は Gate だけを返します。`database` は `Database` で、URL が設定されていなければ `DatabaseNotConfiguredError`（記録できない Gate は、全ての送信を拒否するだけなので、作りません）。作るときに接続はしません。
- **権限。** Application の Role は `audit_events` に INSERT と SELECT だけを持ち（Migration `0025`）、Migration `0087` は何も付与しません（列は Table 単位の権限に含まれます）。送信の行を UPDATE、DELETE、TRUNCATE することも、Trigger や CHECK 制約を外すこともできません（`tests/test_privacy_audit_grants.py` が非 Superuser の Role で確かめます）。`PAW_APP_DATABASE_ROLE` に INSERT が無い Role では、記録できず、送信は全て拒否されます。

#### 許可されること・まだ許可されないこと

Decision 0010 の承認時の条件は「永続の Sink の接続」で、実装が接続し、その方式を [Decision 0023](../../docs/decisions/0023-audit-events-details-for-external-send.md)（Approved、2026-09-26）が承認したので、満たされました。次は**許可されます**:

- Private 由来の Context（`PRIVATE_SOURCE`、`PRIVATE_MEMORY`、`RAW_CONVERSATION`、`SECRET` の Label を付けた `ContextPiece`）を Gate に渡して、Research の Query の下書きから写しを除き、最小化した Query を外部の Provider へ送ること。**ただし `build_research_broker` / `build_privacy_gate` で作った Broker を通す場合だけです。** 送信ごとに、Query の SHA-256 などが `audit_events` に残ります。

次は**今も許可されません**:

- Sink の無い `ResearchBroker`（`preflight` も `unfiltered=True` も無い Broker は `PreflightRequiredError` で検索しません）。`unfiltered=True` の Broker（最小化も Audit もしない。Private 由来の Query には使わない）。
- `PrivacyGate(InMemoryExternalSendAudit())`（Test 用。Process が終わると Record が消え、1,000 件で満杯になる）を、本番で Private 由来の Context に使うこと。
- この Repository には、`build_research_broker` を呼ぶ Application のコードも、Provider の実装（Direct Web、Docs、GitHub、OpenCode）も、HTTP の Endpoint も**まだありません**。条件が外れたのは、それらの Issue が Private 由来の Context を渡してよい、ということで、渡す実装があるわけではありません。有効にするのは、その Context を渡す呼び出し側（その設計を所有する Issue）で、この Repository は、有効にする Code を持ちません。

### Broker への差し込み

```python
# 本番: 永続の Sink（audit_events）をつないだ Broker。database は Database（URL が必須）
broker = build_research_broker(registry, database)

# Test: メモリ上の Sink
# gate = PrivacyGate(InMemoryExternalSendAudit())
# broker = ResearchBroker(registry, preflight=gate)

result = await broker.gather(
    ResearchRequest(draft_query),
    preflight_input=PrivacyInput(context_pieces, project_id),
)
```

- **`gather` は Fail closed です。** `preflight` を渡さず、`unfiltered=True` も渡さない Broker（`ResearchBroker(registry)` だけの呼び出しを含む）の `gather` は、Registry の中身にかかわらず、どの Provider も呼ぶ前に `PreflightRequiredError` を出します。Query が Privacy Filter を通らず、Audit もされずに外へ出るのを、渡し忘れで起こさないためです。例外の文言は固定で、Query も Provider 名も含みません。
- **唯一の明示的な Opt-out は `ResearchBroker(registry, unfiltered=True)` です。** Test と、Private な情報を何も持たない呼び出し側のためのもので、Query を**そのまま**（最小化も Audit も検査もせず）全ての選ばれた Provider へ渡します。Private Source、Memory、会話、Secret から Agent が書いた Query には使わないでください。`preflight` と同時には指定できず（`ValueError`）、`bool` 以外は `TypeError` です。PAW-051 の Test は、この Opt-out で今までどおり通ります。
- `preflight` が無い Broker（`unfiltered=True` を含む）に `preflight_input` を渡すと `PreflightNotConfiguredError` です（確認されると思った Query が、確認されずに出るのを防ぐため）。`unfiltered=True` でない Broker では、先に `PreflightRequiredError`（`PreflightNotConfiguredError` の下位の型）になります。
- `preflight` がある Broker に `preflight_input` を渡さない（`None`）、または `PrivacyInput` でないものを渡すと、Gate は `unclassified_context` で拒否します（Default deny）。
- Provider を選んだ後、どの Provider も呼ぶ前に、Gate が Query を最小化して Audit します。Provider が受け取る Query は、最小化した Query だけです。拒否されると、Provider は 1 つも呼ばれず、`PrivacyRefusal` が `gather` から出ます。
- 選ばれた Provider が 1 つもなければ、何も送られないので、Gate も Audit も動きません。
- 1 回の `gather` につき Record は 1 つです。Time Budget は pre-flight の後から数えます。
- **`ResearchBroker.fetch` は Gate を通りません**（Decision 0010）。`fetch` は Query を持たず、Provider が以前返した Source の Locator（正規化済み）を、その Provider へ戻すだけです。そのため、`preflight` の有無にも `unfiltered=True` にも関係なく、どの Broker でも使えます（`preflight` も `unfiltered=True` も無い Broker でも動きます）。Private な Source を取得してよいかは、Tool Broker（PAW-031）と個々の Adapter の責任です。

### Migration `0087`

`0087_audit_external_send_details.py` は、`audit_events` に NULL 可の JSONB 列 `details` と CHECK 制約 2 つ（`ck_audit_events_details_registered`、`ck_audit_events_external_send_details`）を足します。Table も Trigger も権限も作らず、変えません（上の「Audit の永続化」）。**規則: `details` は、登録された `action` にだけ許します**（登録簿は Model の `DETAILS_ACTIONS` と `ck_audit_events_details_registered`。登録された `action` は、それぞれ閉じた Schema の CHECK 制約を持ちます。今は `research.external_send` の 1 つだけ）。**`action` を登録する（別の `action` が `details` を使う）には、新しい Migration が要ります**（登録簿の制約の置き換えと、その `action` の閉じた Schema の制約）。既定では何も登録しません。この方式と、下の `NOT VALID`・`downgrade` の扱い、拒否した要求を Audit しないこと、`actor_id` を持たないことは、[Decision 0023](../../docs/decisions/0023-audit-events-details-for-external-send.md)（Approved、2026-09-26）が決めています（各点の決定は Decision の末尾の「承認時の決定」）。CHECK 制約は `NOT VALID` で足し、検証しません（追記専用の大きな Table を `ACCESS EXCLUSIVE` の Lock で走査しないため。新しい行は、制約を足した時から検査されます。検証しないのは、下げて上げ直したとき、`details` を失った古い送信の行が検証に失敗しないためでもあります）。
`downgrade` は `details` の列を落とすので、**記録済みの外部送信の Query の指紋と数を破棄します**（行は残ります）。開発・Test 用で、本番では実行しないでください。
`down_revision` は `0026` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087`）。Revision ID は Issue 番号で、鎖の順序ではありません。統合時に Orchestrator が並びを確認します。
Model（`authz/models.py`）と Migration は同じ CHECK の文を繰り返しており（Migration は凍結した写し）、`tests/test_privacy_audit_schema.py` が食い違いを検出します。

### 実装の由来

`rules.py` の各関数は、仕様（Docstring）と Test（270 件）を先に固定してから実装しています。
**最終的な実装は Claude の参照実装です。** ローカルの Qwen3-Coder-30B-A3B に、14 関数の実装を 2 回（各約 265 回の Tool 呼び出し）任せましたが、収束しませんでした。
1 回目は `query_fingerprint`、`truncate_query`、`fold_for_match`、`normalize_text` の 4 関数が Test を通り、2 回目は `abstract_emails` も通りましたが、正規表現を使う残りの関数（`is_private_host`、`strip_credentials`、`abstract_ids`、`abstract_paths`、`abstract_hosts`、`abstract_urls` など）は Test を通せず、途中で構文エラーや、仕様に反する挙動（Credential を除かずに `[REDACTED]` を残すなど）が残りました。
AGENTS.md のとおり、同じ失敗を繰り返したのでエスカレーションし、仕様の Docstring を保ったまま、Claude の参照実装（変異 176 個のうち 173 個を Test が検出。残る 3 個は同値）に置き換えています。ローカルモデルの成果物は、最終物に含まれていません。`abstract_hosts` と `is_private_host` の Host の書式（IPv6 の Zone ID、末尾の Dot、User 情報、`[]` の無い IPv6）の追加分は、その後に Claude が拡張し、その部分の正規表現と判定に手で入れた変異 40 個のうち 38 個を Test が検出しました（残る 2 個は同値: `[]` の無い IPv6 の `:` の後が空でもよいか、と、空の Host の判定が `%` の判定の前にあるか。どちらも結果が変わりません）。
上の「Test を通り」は、当時の仕様のことです。`fold_for_match` と `find_copied_spans` の当時の仕様（1 文字ずつ `lower()`、長さは変わらない）は、`ß` と `SS` などを別の文字として扱う誤りがあったため、独立レビューを受けて、完全な Case folding（`str.casefold`、長さが増えることがある）に改めました。Docstring と Test は新しい仕様に合わせて更新し、現在の実装はその仕様に対する Claude の実装です。

### 制限と未確認の点

- **検出できるのは Text の写しだけです。** 言い換え、翻訳、Base64 以外の符号化、文字を分けて送る方法、Context に載っていない情報は検出できません。Prompt Injection を受けた Agent に対する完全な防御ではありません。
- ラベルは呼び出し側が付けます。付け忘れた Private な Text は、`PUBLIC` として扱われます（ラベルを付けない場合は拒否されます）。
- Private な Host の判定は構文だけです（IP、`localhost`、Dot の無い名前、末尾が `local` `internal` `lan` `home` `corp` `intranet` `localdomain` `private` `arpa`、`%` を含む名前。`%` は IPv6 の Zone ID（`fe80::1%eth0`、URL では `%25eth0`）で、DNS の名前には無いので、公開名とはみなしません。IPv4 に Zone は無いので `1.2.3.4%eth0` のような組み合わせも同じ扱いで、`%` を含む名前は、`%` の前が何であっても Private として消します）。`git.example.com` のような、外から見ると普通の名前の Private な Host は判定できず、URL の Host としては残ります。Dot の無い名前は、単語との区別がつかないため、URL の外では残ります。
- URL の外の Host は、空白で区切られた 1 語の全体が Host（User 情報、Port、Path を除く）である場合だけ消えます。`host=db.internal` や `db.internal,port=5432` のように他の文字と続いている語、`_` や ASCII 以外の文字を含む名前（`my_db.internal`、`データ.corp`）、Zone ID に `/` や `[` `]` を含むもの（`[fe80::1%a/b]:80`）は 1 語の Host として認識できず残ります（URL の中の Host は `urlsplit` が解析するので、名前の文字の制限はありません）。
- `%` を含む名前は、URL の外でも 1 語の全体が次のどちらかの形であれば Host として認識し、`is_private_host`（`%` を含む Host は Private）に渡して消します。(1) Dot で区切った 2 つ以上の Label（`A-Z a-z 0-9 _ -`、`%` と 16 進数 2 桁の符号化を含んでもよい）。Dot を表す `%2e`（と、もう一度符号化した `%252e`）は Dot として扱います（`db.%69nternal`、`db%2einternal`、`10.0.0.%31`）。(2) (1) の後に `%` と Zone ID（`A-Z a-z 0-9 . _ ~ % -`）が付いたもの（`db.internal%eth0`、`1.2.3.4%25eth0`、`db.internal%`）。Zone ID の前の名前には ASCII の英字が 1 つ以上要ります（`%` 符号化の 16 進数の字も数えます。数字だけの点線 4 つ組の IPv4 は除く）。`3.5%`、`12.5%off`、`3.5%increase` のような割合を Host にしないためです。ここでは Port（`:5432`）、Path、User 情報も付けられます。**残るもの**: Dot の無い語（`100%`、`50%off`、`%eth0`、`db%eth0`、`C%2B%2B`、`hello%20world`）、`%` の後が 16 進数 2 桁でも Zone ID でもない Label（`db.%zzinternal`、`%.2f`、`%s.%d`）、空の Label（`db..%69nternal`、`db.%2einternal`）、3 回以上符号化した Dot（`%25252e`）、`_` を含む名前の Path にだけ `%` があるもの（`my_db.internal/a%20b`。`%` を含む Host ではないので、上の `_` の制限のまま残ります）。**過剰に消すもの**: `%` 符号化を含む Dot 付きの名前は、Host でなくても消えます（`my%20file.txt`、`report%202024.pdf`）。`%` が Private な Label のどの文字でも隠せるためで、Decision 0010（Approved）が「過剰に消す方向」として承認しています。Regex は 2 段で、名前を貪欲に 1 回だけ読み（`%2e` は Label の文字にならないので曖昧さがなく、線形時間）、Zone ID は文字クラス 1 つです（`test_the_host_rules_take_linear_time_on_one_very_long_token` が 40 万文字の 1 語で確かめます）。`[]` の無い IPv6 は `ipaddress` が受理する書式だけを消すので、`12:30`、`aa:bb:cc:dd:ee:ff`（MAC）、`std::vector` は残りますが、`a::b` のように IPv6 として有効な語は消えます。語末の `:` は先に句読点として取り除くので、`::` で終わる圧縮形（`fd00::`、`2001:db8::`）は、取り除いた部分が `::` で始まり、取り除いた後の語が空でないときに限り、`::` を付け直した形を 1 回だけ IPv6 として調べます（`fd00::.`、`(fd00::)` も消えます。`::` を付け直すのは 2 個までで、線形時間です）。`note:`、`fd00:`、`10:30:`、`std::` と、前の語が無い `::` だけの語は残ります。この形の語も、有効な Address であれば消えるので、16 進数の字だけで作れる語（`Bad::`、`Face::`）も消えます。この過剰な除去は、Decision 0010（Approved）で Human が承認しています。
- **Credential を先に消すので、写しの検出は Credential を除いた Draft に対して行います。** Draft が Private な Context の 1 続きの写しで、その途中に Credential があると、Credential の前後に分かれた 2 つの写しが、それぞれ窓（16 文字、`SECRET` は 4 文字）より短いと、その断片は写しとして検出できず残ります。断片は窓の長さ未満で、Credential 自体は残りません。
- **写しが触れた語は全体を消します**（上の手順 4）。書き換えられる語は「1 続きの文字」単位で判断するので、URL の Path の一部だけが Context と共通でも、URL の Host まで消えます（Private な Context から来た URL とみなします）。この過剰な除去は、Decision 0010（Approved）で Human が承認しています。
- **IPv6 の Network（CIDR 形式）は、`[]` の有無にかかわらず消します**（Decision 0010）。Address（`ipaddress` が受理するもの。Zone ID があってもよい）、`/`、1 桁以上の ASCII 数字が、語の全体であるときです（`fd12:3456:789a::/48`、`fd00::/8`、`fe80::1%eth0/64`、`::/0`、`::1/128`、`[fd12::/48]`、`[fd12::]/48`、`[fd12::/48, fd00::/8]` の各項目）。以前は、`/` が 1 つで Path の規則に当たらず、`[]` が無いので Host の規則にも当たらず、`fd12:3456:789a::/48` が外へ出ていました。**Prefix 長の範囲（0〜128）は検査しません**: `fd12::/129` のように不正でも、Address が分かるので消します（IPv4 の `10.0.0.0/8` を消すのと同じ方向です）。`/` の後が数字だけでない語（`a::b/c`、`fd12::/`、`fd12::/48x`、`fd12::/4/8`）は Network ではないので残し、Address でない語（`10:30/12:00`、`aa:bb:cc:dd:ee:ff/48`、`std::a/2`、`3:2/5`）、日付（`2020/01/02` は Path の規則が消すことがあります）、分数も残ります。`--subnet=fd12::/48` のように他の文字と続く語と、`["fd12::/48"]` のように `[` の内側に引用符がある語は、1 語の Host として認識できず残ります（`[` は IPv6 の Literal のために取り除かないので、IPv4 の `[10.0.0.0/8]` のように `[` で始まる語も、以前から残ります）。Regex は文字クラスが 1 つの `:` で分かれる形で、線形時間です（`test_the_host_rules_take_linear_time_on_one_very_long_token` が 40 万文字の 1 語で確かめます）。
- 4 文字の窓は、`SECRET` に近い普通の語（`internal` の `nter` など）も消します。Query が読めなくなることがあります。
- 写しの検出は文字の並びの比較です。Case folding は Unicode の 1 文字ずつの対応（`str.casefold`）だけで、言語ごとの規則（トルコ語の `I` と `ı` など）、発音が同じ別の綴り、アクセント記号の有無の違い（`e` と `é`）は同じとはみなしません。
- 日付（`2026/09/24`）など、規則に当たる正当な語も消えます（過剰に消す方向に倒しています）。
- 処理は同期で、CPU を使います。上限（Draft 2,000 文字、Context 合計 400,000 文字。書かれたままの文字数と、NFKC・Case folding 後の文字数の両方）で処理量を抑えていますが、Event Loop の上で動きます。展開する Text（U+FDFA など）は、展開後の文字数で拒否するので、窓の集合は作られません。上限ぎりぎりの Context は、通常の Text でも、Event Loop を数十ミリ秒から 0.1 秒程度止めます（この Repository の開発機で測った目安で、保証する値ではありません。`test_a_context_that_expands_past_the_limit_is_refused_before_any_text_work` は 1 秒未満だけを確かめます）。
- **拒否した要求は Audit しません**（Decision 0010）。拒否の理由（`unclassified_context` など）は、Record にも `audit_events` にも残りません。Audit できなかった送信（`audit_failed`）も、記録できなかったから拒否したので、記録がありません（Log に固定の型名が 1 行出るだけです）。
- Audit の行は、Query の指紋（SHA-256）と数だけです。**何を検索したかは、行から分かりません**（本文を持たない、という要件のとおり）。Query を知っている人が、その SHA-256 で行を探すことはできます。
- 保存期間、Partition、古い行の退避はありません。`audit_events` は削除できないので、送信ごとに 1 行ずつ増え続けます（認可の節の制限と同じ）。
- 送信の行は、Application の Role が INSERT できる Table にあるため、**Application が侵害されれば偽の行を足せます**（認可の節の「守れないもの」と同じ）。本文が入らない、行を書き換えられない、は CHECK 制約と権限が守ります。
- `PostgresExternalSendAudit` は、PostgreSQL 18 の実 DB、ソケットを閉じる Stub Server、Proxy で途中から止まる実 DB で確かめました。Database が遅い・落ちているとき、Research の検索は全て止まります（Fail closed の意図した結果です）。
- 期限は Gate の引数（`audit_timeout_seconds`）で、環境変数の設定はありません（Decision 0010 が暫定値として承認した 5 秒）。
- **接続の確立の途中で打ち切られた書き込み**（`Database._abort` が、まだ接続の無い Task を Cancel する経路）は、Task が終わっても、その接続の Socket が Python の Garbage Collection まで開いたままに見えることがあります（応答しない Stub Server を使う Test で、Server の終了が止まる現象として観測しました。原因は推測で、確認していません）。枠（同時に動く書き込み）は Task が終わるまで保持するので、**同時に動く書き込みは Pool の大きさまで**ですが、開いている Socket の数は、その瞬間、それを超えることがあります。`Database` の既存の動作で、この Issue では変えていません（Test は `HangingPostgres` の終了で `close_clients` を使い、動く書き込みの数の上限だけを確かめます）。
- `Fingerprint` は塩なしの SHA-256 です。Query が Public な内容になっていることが前提です。
- 数値と規則は [Decision 0010](../../docs/decisions/0010-research-privacy-filter-policy.md)（Approved、2026-09-25）にまとめています。数値は暫定値として承認されたもので、変更する場合は新しい Decision から `Supersedes` します。

### Test

`apps/backend/tests/test_privacy_*.py` です。標準 `unittest` だけです。`test_privacy_audit_*.py`（永続の Sink、#87）以外は、DB も Network も使いません。
`test_privacy_audit_event.py`（Record → 行の変換、Field ごとの検証、改ざんされた Record、本文が入らないこと）と `test_privacy_audit_factory.py`（Sink と構築経路の引数、`Database` を差し替えた Broker の順序と失敗）は DB なしで、`test_privacy_audit_postgres.py`（実 PostgreSQL: 行の中身、Provider が受け取った Query の SHA-256 との一致、追記専用、並行、Fail closed）、`test_privacy_audit_schema.py`（Migration `0087` の上げ下げ、Model との差、CHECK 制約の各条項）、`test_privacy_audit_grants.py`（非 Superuser の Role: `0087` が何も付与しないこと、`audit_events` の権限が INSERT と SELECT だけであること、その Role で `test_privacy_audit_postgres.py` の Class を実行）、`test_privacy_audit_stall.py`（応答しない Server が Gate の期限で拒否になること、枠と接続が戻ること。Stub と、途中で止まる Proxy 越しの実 DB）は `PAW_TEST_DATABASE_URL` を設定したときに実行します（`test_privacy_audit_stall.py` の Stub の Test は設定なしでも動きます）。
`test_privacy_rules_text.py`、`test_privacy_rules_abstract.py`、`test_privacy_rules_properties.py` は `rules.py` の各関数を、`test_privacy_gate.py` は Gate（拒否、最終検査、Audit の失敗。Class 名に Credential や改行を入れた例外、Metaclass の `__name__`・`__getattribute__`・`__hash__`・`__eq__` が例外になる Class を Sink が上げても、Log の型が固定の `adapter_error` で、拒否が `audit_failed` のままであること）を、`test_privacy_broker.py` は `ResearchBroker` への差し込みを、`test_privacy_contract.py` は値の検証を確かめます。
Timeout の Test は、永遠に待つ Sink を 0.2 秒で打ち切り、成功する経路は即座に終わる構成です（30 秒の Guard で CI の停止を防ぎます）。

## Evidence / Claim Provenance

[PAW-052](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/44)（Revision `0052`）で実装しました。
`paw_backend/research/provenance/` は、Research の結果について「どの主張（Claim）を、どの出典（Source）が支持または否定するか」と、
「どの回答・Task がその Claim を使ったか」を **Project ごとに** 残します（[要件](../../REQUIREMENTS.md)の「Evidence / provenance」）。
Research Scratch（24 時間 TTL）とは別の Table で、Long-term Memory とも Foreign Key でつながりません。Source の本文は保存せず、Hash だけを持ちます。
**HTTP の Endpoint はありません。** `ProvenanceStore` は `TaskService`、`ScratchStore` と同じく認可を行わず、権限の確認は呼び出す側（API 層）の仕事です。
選んだ規則のうち要件にないものは [Decision 0011](../../docs/decisions/0011-research-provenance-model.md)（Approved、2026-09-25 に Human が承認）にまとめています。

| ファイル | 内容 |
| --- | --- |
| `models.py` | 6 つの Table の Model（`SourceRow`、`ClaimRow`、`ClaimSourceRow`、`ClaimUseRow`、`ClaimRelationRow`、`SourceRelationRow`） |
| `records.py` | 入力（`SourceInput`、`SourceLinkInput`、`Reference`。作った時点で検証する）と返す値（`Source`、`Claim`、`SourceLink`、`Relation`、`TracedClaim`、`RecordedClaim`、`Trace`） |
| `validation.py`、`errors.py`、`limits.py` | 引数の検証（DB を使わない純粋関数）、型付きの Error、上限 |
| `rules.py` | 純粋な規則（正規化と Fingerprint、組の順序、Source の統合、追跡結果の組み立て） |
| `queries.py` | DB の文（1 つの関数が 1 つの仕事） |
| `mapping.py` | 行から値への変換 |
| `store.py` | `ProvenanceStore`（Clock は注入）: 検証、Transaction、Lock、Error の変換 |

### Table

| Table | 内容 |
| --- | --- |
| `research_sources` | 取得した Source。`(project_id, locator, content_hash)` で 1 件。`locator` は `canonicalize_locator`（PAW-051）の結果、`source_type`（`SourceType`）、`title`（300 文字まで）、`fetched_at`、`published_at`（不明なら NULL）、`created_at` |
| `research_claims` | Claim。`(project_id, text_fingerprint)` で 1 件。`claim_text`（2000 文字まで）、`task_id`（`tasks.id` への Foreign Key、`ON DELETE SET NULL`）、`created_by`、`created_at` |
| `research_claim_sources` | Claim と Source の対応。`(claim_id, source_id)` が Key、`stance`（`supports` / `contradicts`） |
| `research_claim_uses` | 回答・Task が Claim を使った記録。`(claim_id, ref_kind, ref_id)` が Key（`ref_kind` は `answer` / `task`） |
| `research_claim_relations`、`research_source_relations` | Claim 同士・Source 同士の対称な Relation `duplicate` / `contradiction`。`low_id < high_id` の組で 1 回だけ持ち、1 組に 1 つ |

- **Project をまたがない。** 対応・使用・Relation の Table は `project_id` を持ち、Claim と Source を複合 Foreign Key `(id, project_id)` で参照します。Application が間違えても、2 つの Project の行を結ぶ行は DB が拒否します。
  全ての Method は `project_id` を受け取り、その Project の中だけで探します。他の Project の ID は「存在しない」と同じ扱いです。
- `project_id`、`created_by` は素の UUID です（projects と users の Table がまだありません）。回答の ID（`ref_id`）も、Answer の Table がないため素の UUID で、存在は確認しません。
- **不変。** Application の Role は 6 つの Table に SELECT と INSERT を持ちます（UPDATE は持ちません。誤りは書き換えではなく、新しい記録で訂正します）。DELETE は Decision 0028（Issue #88、Migration `0088`）で `purge_projects` のためだけに追加され、それ以外の経路はいまも読み取りと追加しかしません。

### 記録と重複

`record_claim(project_id, *, created_by, text, sources, task_id=None)` は 1 つの Transaction で次を行います（どれか 1 つでも失敗すれば全て取り消します）。

1. `task_id` があれば、その Project の Task であることを確認します（なければ `InvalidProvenanceInputError("task_id", UNKNOWN_REFERENCE)`）。
2. Claim: 正規化した本文（NFKC、大文字小文字の畳み込み、空白の連続を 1 つに）の Fingerprint が同じ Claim がその Project にあれば **それを使い**（`created=False`。最初の本文・作成者・Task・時刻が残る）、なければ作ります。
3. Source: `(locator, content_hash)` が同じ Source があればそれを使い（最初の記録が残る）、なければ作ります。同じ URL でも Hash が違えば別の Source です。
4. 対応: Claim と Source を Stance 付きで結びます。同じ Stance の再記録は何もせず、逆の Stance は `ProvenanceConflictError` です。
5. Claim の Source は合計 50 件まで（`ProvenanceLimitError`）。1 回の呼び出しは 1〜20 件です。
6. `task_id` があれば、その Task を Claim の利用者として登録します。

`SourceInput.from_metadata(metadata)` は PAW-051 の `SourceMetadata` から Source を作ります（`retrieved_at` が `fetched_at` になり、Provider の種類・ID と `private_source` は記録しません）。
同じ呼び出しを 2 回しても、2 回目は何も変えません（`created=False`、`new_links=0`）。1 回の呼び出しの中で同じ Source が 2 回出てきたら 1 件に統合し（最初が残る）、Stance が食い違えば `sources` / `CONFLICT` です。

### duplicate / contradiction

`mark_related(project_id, *, entity, kind, first_id, second_id, created_by)` は、2 つの Claim（または 2 つの Source）に `duplicate`（同じことを言う）か `contradiction`（両立しない）を張ります。

- 対称です。`(a, b)` と `(b, a)` は同じ Relation で、`low_id < high_id`（`UUID.int` の順）で 1 回だけ保存します。
- 1 組に Relation は 1 つ。同じ種類の再記録は最初のものを返し、逆の種類は `ProvenanceConflictError` です。自分自身との Relation は `SELF_REFERENCE` です。
- 推移律は扱いません（A と B、B と C が `duplicate` でも、A と C は張らない限り無関係です）。
- 表現の違う Claim を自動で `duplicate` にはしません。Fingerprint が同じ場合だけ、記録の時点で 1 つの Claim にまとまります。
- `list_relations(project_id, entity, entity_id)` は、その Claim（または Source）の Relation を返します（`contradiction` が先、次に相手の ID の順）。

### 回答・Task からの追跡

- `add_reference(project_id, *, reference, claim_ids, created_by)` は、回答（`Reference.answer(id)`）または Task（`Reference.task(id)`）が Claim を使ったことを記録し、新しく記録した数を返します（1〜50 件、重複は 1 件）。Task の参照は、その Project の Task でなければなりません。
- `trace(project_id, reference, *, limit=100)` は、その参照が使った Claim と、それぞれの Source（`source_type`、`fetched_at`、`published_at`、Stance）と Relation を返します。
  Claim は `(created_at, id)` の順、1 つの Claim の Source は「支持が先、取得の新しい順、ID の順」です。
  `limit` は 1〜200 で、超える Claim があれば `truncated` が True です。`Trace.sources` は、全 Claim の Source を重複なく、現れた順に並べます。
  誰も使っていない参照、存在しない参照、他の Project の参照は、区別なく空の Trace です。1 つの Snapshot（`REPEATABLE READ`、読み取り専用）で、Lock を取りません。
- `get_claim(project_id, claim_id)` は 1 つの Claim を、同じ形（`TracedClaim`）で返します。

Claim を記録した Task は自動で利用者になるので、`trace(project_id, Reference.task(task_id))` でその Task の Claim と Source を辿れます。回答から辿るには、回答の Claim を `add_reference` で登録します。

### 同時実行と権限

`store.py` の冒頭にも書いています。

1. 同じ本文の Claim を同時に記録すると、一意制約で 2 番目以降は待ち、既存の Claim に Source を足します（`created=True` は 1 つだけ）。
2. Claim ができた後、その Claim の Advisory Lock（Transaction の間）を取ってから Source を結びます。同じ Claim への同時の追加は順に実行され、50 件の上限を超えません。
   Row の Lock（`FOR UPDATE`）は使いません。Application の Role に UPDATE がなく、`FOR UPDATE` と `FOR KEY SHARE` は UPDATE 権限を要するためです。
3. Source は `(locator, content_hash)` の順に作ります。重なる Source を逆順に持つ 2 つの呼び出しが、互いを Deadlock させません。
4. 書き込みの Transaction は `SET LOCAL lock_timeout`（`lock_timeout_ms`、既定 5000）で始まります。待ちが超えた場合と、DB が Deadlock を解消した場合は `ProvenanceBusyError` です（取り消し済み、再試行できます）。
5. 読み取り（`get_claim`、`trace`、`list_relations`）は Lock を取らず、待ちません。

**Application の Role の権限。** 共通の `grant_app_privileges`（PAW-025）で、6 つの Table に SELECT・INSERT・DELETE（DELETE は Migration `0088`、Decision 0028）を付けます（UPDATE の列は付けません）。
`test_provenance_grants.py` は、この Role で Store と Query の Test を全て実行し、権限の一致と、書き換え・`TRUNCATE`・`ON CONFLICT DO UPDATE`・Schema の変更・Project をまたぐ対応の拒否を確かめます。DELETE は Table 単位の付与で、PostgreSQL には「`purge_projects` からだけ」という絞り方はありません。実際に DELETE を実行する経路は `purge_projects` の 1 つだけで、他の全ての Method は今までどおり読み取りと追加しかしません。
**Migration の鎖。** Migration `0088` の `down_revision` は `0086` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087 → 0022 → 0083 → 0043 → 0030 → 0027 → 0071 → 0086 → 0088`）。Table を作らず権限を広げるだけなので、Revision 0052（この 6 Table を作った）より後であれば足り、Merge の順に、その時点の最新（`0086`）の後ろへ並べています。

### Project 削除時の扱い（Issue #88、Decision 0028）

`purge_projects(project_ids)` は、`ProjectService.purge_expired` が Deleted にした Project の ID を受け取り、その Project の 6 つの Table の行を**全て削除**します（`RepositoryService.purge_projects`、`ScratchStore.purge_projects` と同じ、Decision 0008 の「各領域の Service が消す」分担）。
Project 自体は素の UUID の参照（外部キーなし）なので、対象は呼び出しごとに `projects.status = 'deleted'` を確認してから絞り込み、まだ Deleted でない Project の Provenance には触れません。1 つの Transaction の中で、外部キーの向き（`research_claim_sources` → `research_claim_uses` → `research_claim_relations` → `research_source_relations` → `research_claims` → `research_sources`）どおり、子から先に削除します。
Backend 自身の Orchestrator だけが呼ぶ内部 Method（User も Agent も呼べません）で、`project_ids` は最大 `MAX_PURGE_PROJECTS`（500）件、空でも Error にはならず `()` を返します。少なくとも 1 つの Table に行があった Project の ID だけを返し、冪等です。
Decision 0011 が今回まで残していた「Project 削除時に Provenance をどう扱うか」（消す・残す・匿名化する）を、Decision 0028 が「消す」と決めています。「唯一の Provenance を失う Memory」（[要件](../../REQUIREMENTS.md)の「User Memory」）は、Long-term Memory がまだ Research の Provenance / Scratch のどの行も参照していない（`memory_sources.source_type` に `research_claim` 等の種類がない）ため、この PR の対象外です。Decision 0028 を参照してください。
Test は `tests/test_provenance_purge.py`、`tests/test_provenance_grants.py::PurgeProjectsAsAppRole`。

### 上限と入力の検証

上限は Decision 0011 で暫定値として承認された値で、定数として変更できます。Claim の本文は 2000 文字（Unicode の Code Point）、Source の `title` は 300 文字、Locator は正規化後 2048 文字です。1 回の `record_claim` は Source 20 件、`add_reference` は Claim 50 件、Claim あたりの Source は合計 50 件、`trace` は Claim 200 件までです。
型は変換しません（`"supports"` は `Stance` でなく、`bool` は `int` でなく、UUID の文字列は UUID でなく、Naive な日時は UTC でありません）。NUL と UTF-8 にできない文字は拒否します。
全ての要素を検証してから統合します。時刻は全て aware で、UTC の同じ瞬間に変換します。
Error の Message は固定文字列（Field 名と理由の語彙）で、入力の内容（本文、Locator、ID）・DB の Message を含みません。DB の Error（接続断など）は、Lock の待ち超過と Deadlock 以外は加工せず伝わりますが、SQL の引数を含みうるため、呼び出し側は `str(error)` を User へ見せないでください。

### 呼び出し側の認可

Endpoint は次の Issue の仕事です。次の対応を [Decision 0011](../../docs/decisions/0011-research-provenance-model.md) で承認しました（Backend では未強制）。読み取り（`get_claim`、`trace`、`list_relations`）は `project.read`。`record_claim`、`add_reference`、`mark_related` は `project.task.run`。

### 実装の由来

`rules.py`（純粋な規則）と `queries.py`（DB の文）は、仕様（Contract と Test）を先に固定し、その Test だけを合格基準にして書く前提の Module です。
それ以外（Model、Migration、`validation.py`、`records.py`、`store.py`、Test）は仕様の側が書いています。
**最終的な実装は Claude の参照実装です。** ローカルの Qwen3-Coder-30B-A3B に、16 関数の実装を 2 回（各約 265 回の Tool 呼び出し）任せましたが、収束しませんでした（1 回目は SQL の文の構文を壊し、2 回目も構文エラーが残り、全 Test の Module が Import できない状態でした）。
AGENTS.md のとおり、同じ失敗を繰り返したのでエスカレーションし、仕様の Docstring を保ったまま、Claude の参照実装（変異 76 個のうち 75 個を Test が検出。残る 1 個は同値）に置き換えています。ローカルモデルの成果物は、最終物に含まれていません。

### 制限と未確認の点

- Migration `0052` の `down_revision` は `0046` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052`）。
- 回答・Task から Claim への向きだけを引けます。「この Source を使った回答」への逆引き（Source が古くなったときの影響調査）はありません。
- Source の `private_source`、Provider、License、Claim の `confidence` は記録しません（[Decision 0011](../../docs/decisions/0011-research-provenance-model.md)）。
- 削除・保持・Project 削除時の扱いはありません（Application は削除できません）。Project 削除時の Provenance の扱い（消す・残す・匿名化する）は、Decision 0011 で今は決めないとし、Issue [#88](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/88) で別の Decision にします。1 Project あたりの件数の上限（Quota）もありません。
- `published_at` が `fetched_at` より後でも拒否しません（ページの日付は不正確なことがあるため）。
- Claim の Fingerprint は、正規化した本文が同じかだけを見ます。同じ意味の別の表現は、`mark_related` で明示します。
- Advisory Lock の Key は Claim の ID の Hash（64 bit）です。衝突すると無関係な 2 つの Claim が互いを待ちますが、結果は正しいままです。
- Deadlock が実際に起きた場合の `ProvenanceBusyError` への変換は、Driver の Error を作る Test で確認しています。実際の Deadlock を起こす Test はありません（順序を固定して起きないようにしています）。

### 承認済みの点と、残る判断

[Decision 0011](../../docs/decisions/0011-research-provenance-model.md) は 2026-09-25 に承認されました（「承認時の決定」を参照）。
上限（本文 2000 文字、Source 50 件など）は暫定値として承認されており、定数なので変更できます。
Project 削除時の Provenance の扱いは、Issue [#88](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/88) で別の Decision にします。

### Test

`apps/backend/tests/test_provenance_*.py` と `provenance_support.py` です。標準 `unittest` だけです。
DB を使わない Test（`records`、`validation`、`rules`、`store_validation`、`store_wiring`、`migration` の一部）と、実 PostgreSQL の Test（`PAW_TEST_DATABASE_URL` が未設定なら Skip）があります。
期待値は SQL で用意して SQL で確かめ、Store の別の Method には頼りません。並行の Test は、別の接続で Lock を持たせて「待っている」状態を確かめ、機械の速さに頼りません。

## Project CRUD / Membership / Lifecycle

[PAW-026](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/23)（Revision `0026`）で実装しました。設計は [要件](../../REQUIREMENTS.md)の「Project roles and membership」「Project lifecycle」「New Project defaults」と
[Decision 0004](../../docs/decisions/0004-rbac-capability-and-audit-policy.md)（承認済み）に従い、要件が決めていない選択は [Decision 0008（承認済み）](../../docs/decisions/0008-project-membership-and-lifecycle-policy.md)にまとめています。
**Decision 0008 は 2026-09-25 に Human が承認しました。** 招待の期限（14 日）、Member と招待の合計（200）、Project 名と説明の長さ（1〜100 文字、2,000 文字）は暫定値として承認されました。Project 名と説明の長さは DB の CHECK 制約にも書かれているため、変えるには新しい Migration と `models.py` の変更が要ります（`limits.py` の定数だけでは足りません）。Member と招待の合計は `limits.MAX_MEMBERS_PER_PROJECT` で、招待の期限は `domain.invite_expiry` で決まり、どちらも Migration は要りません（詳しくは Decision 0008 の「背景」）。
HTTP の API は Issue [#184](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/184) で足しました（[HTTP の API](#http-の-apiissue-184decision-0066-approved)）。`ProjectService` は、認証済みの `Principal` を受け取り、`Authorizer` で判定します。
作成・招待への応答・退出の Capability（`project.create`、`project.invitation.respond`、`project.leave`）は [Decision 0022（Approved、2026-09-26。0008 の 5 を置き換え、0004 を拡張する）](../../docs/decisions/0022-project-lifecycle-capabilities.md) に従った、Issue [#82](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/82) の実装です（[認可と Audit](#認可と-audit)）。

| ファイル | 内容 |
| --- | --- |
| `models.py` | `projects`、`project_members`、`project_task_stops` の Model |
| `limits.py` | 上限と時間の定数（名と説明の長さ、30 日は DB の CHECK 制約と一致することを Test が検証。招待の期限 `INVITE_TTL` は記録だけで、実際の値は `domain.invite_expiry`） |
| `records.py`、`errors.py` | 返す値（`Project`、`Member`、`PendingInvite`、`PurgeResult`、管理者向けの一覧の `AdminProjectSummary` / `AdminProjectPage`）、状態の Enum、型付きの Error |
| `validation.py` | 引数の検証（DB を使わない純粋関数） |
| `domain.py` | Lifecycle と Membership の規則（純粋関数。状態遷移の表、30 日、招待の期限、最後の Manager） |
| `store.py` | SQL（1 文 1 関数。Transaction・Lock・Timeout・認可は持たない） |
| `cursor.py` | 管理者向けの全 Project 一覧の Keyset Cursor（不透明。符号化と、敵対的な入力の検証）（[Issue #84](#管理者向けの全-project-一覧issue-84)） |
| `service.py` | `ProjectService`（Transaction、Lock、認可、規則の組み立て。Clock は注入） |
| `task_stop.py` | `ProjectTaskStopper`: Delete 開始で記録された Task 停止の要求を実行する Processor（[Delete 開始時の Task 停止](#delete-開始時の-task-停止outbox-と-processor)） |
| `task_gate.py` | `ProjectStateGate`: `TaskService` と `TaskQueue` に渡す Project の状態 Gate（Active 以外の新しい作業を、書き込みと同じ Transaction で拒否する。[Project の状態 Gate](#project-の状態-gateissue-83)） |
| `transaction.py` | Lock Timeout 付きの Transaction（`ProjectService` と `ProjectTaskStopper` が共有する）と、他の部品の Transaction の中で Project の行を `FOR SHARE` で Lock する `share_lock_status`（待ちは有界。Gate と Processor が使う） |

### Table

| Table | 内容 |
| --- | --- |
| `projects` | Project 1 件。`name`（1〜100 文字、前後に空白なし）、`description`（なし、または 1〜2000 文字）、`status`（`active` / `archived` / `pending_deletion` / `deleted`）、`created_by`、`created_at`、`updated_at`、`deletion_started_at`、`deletion_scheduled_at`、`deleted_at` |
| `project_members` | 受諾済みの Member（`status = 'active'`）か招待（`status = 'invited'`）。`(project_id, user_id)` が Key で、1 人が 1 Project に持てる行は 1 つ。`role`（`manager` / `contributor` / `viewer`）、`invited_at`、`invite_expires_at`、`joined_at` |
| `project_task_stops` | 「この Project の Task を止める」要求（Outbox）。`project_id` が Key で 1 Project に 1 行。`requested_at`、`processed_at`（未処理の間は `NULL`）。`begin_deletion` が Project の状態を変える**同じ Transaction で**書く。部分 Index `ix_project_task_stops_open`（`processed_at IS NULL`）が未処理の要求を古い順に引く |

- **Repo なしで作れます。** `projects` に Repository の列はありません（Repo の紐付けは PAW-027）。作成には Project 名だけが要り、作成者が最初の Manager になります。
- **Pending deletion は 30 日。** `deletion_scheduled_at = deletion_started_at + interval '720 hours'` を CHECK 制約で強制します（`interval '30 days'` はセッションの Time Zone の暦日で、夏時間の切り替えで 1 時間ずれるため時間で書きます）。
- **削除しても行は残る。** `projects` は DELETE しません（Application の Role にも DELETE を与えていません）。Deleted は墓石で、名前は `Deleted Project`、説明は消去、`id`・作成者の不透明な ID・時刻は残します。
- CHECK 制約: 状態と時刻の対応（`deletion_*` は Pending deletion と Deleted のときだけ、`deleted_at` は Deleted のときだけ、招待の期限は招待のときだけ、`joined_at` は受諾済みのときだけ）を DB が強制します。
- **Foreign Key**: `projects.created_by → users.id`（`ON DELETE SET NULL`）、`project_members.project_id → projects.id`（`ON DELETE CASCADE`）、`project_task_stops.project_id → projects.id`（`ON DELETE CASCADE`）、`project_members.user_id → users.id`（`ON DELETE RESTRICT`: Member や招待のある User は物理削除できません。User の削除の流れは先に Member を外します）。
  **`users`（Revision `0021`）が鎖の前にあることが必要です。**
- Migration `0026` の `down_revision` は `0052` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026`）。`0021`（`users`）が `0026` より前にあることが必要です（`project_members` が `users` を参照します）。
- **Application Role の権限**（`grant_app_privileges`、`test_projects_grants.py` が実 DB で確認）: `projects` は SELECT / INSERT と、UPDATE は `name`・`description`・`status`・`updated_at`・`deletion_started_at`・`deletion_scheduled_at`・`deleted_at` の 7 列だけ（DELETE なし。`id`・`created_by`・`created_at` は書き換えられません）。
  `project_members` は SELECT / INSERT / DELETE と、UPDATE は `role`・`status`・`joined_at`・`invite_expires_at` だけです。
  `project_task_stops` は SELECT / INSERT と、UPDATE は `requested_at`・`processed_at` だけです（DELETE なし。要求は「いつ Task に停止を求めたか」の履歴で、`project_id` も書き換えられません。再度の Delete 開始は同じ行への `INSERT ... ON CONFLICT DO UPDATE`、Processor は `processed_at` の更新）。TRUNCATE と Schema の変更は誰にも与えません。`users` は読むだけです（`0021` の権限）。
  停止の Processor が読む `tasks`、Task を止める `TaskService` と `TaskQueue` の権限は、PAW-032 / PAW-033 の Migration のものです（`test_projects_grants.py` が Processor の Test も同じ Role で実行し、足りることを確認します）。
  Migration に加えて、`tests/test_projects_grants.py` は Service の Test を全てこの Role で実行します。
- `0026` の FK のうち 3 つは `ALTER TABLE ... ADD CONSTRAINT` の手書きの文で付けています。既存の Test（`test_task_persistence.OfflineMigrationTest`）が、鎖全体の SQL に `FOREIGN KEY(project_id)` の文字列がないことで「`tasks` に外部キーがない」ことを確かめているためです（上の 3 つは `projects` の Key で、`tasks` とは無関係）。統合時にその Test を `tasks` の DDL に絞ることを勧めます。

### Lifecycle

```text
Active ⇄ Archived
   ╲        ╲
    ╲        ╲ Delete 開始（確認: Project 名の入力）
     └────────→ Pending deletion（30 日）──→ Deleted（Purge。墓石）
                     │
                     └── 復元（30 日以内）→ Archived
```

| 操作 | 許可する人（`project.lifecycle.manage`） | 遷移 |
| --- | --- | --- |
| `archive` | Manager、Owner、Admin | Active → Archived |
| `unarchive` | 同上 | Archived → Active（**Archived からの復帰**） |
| `begin_deletion(confirm_name)` | 同上 | Active / Archived → Pending deletion。`deletion_started_at = now`、`deletion_scheduled_at = now + 30 日`。**同じ Transaction で** Task 停止の要求（`project_task_stops`）を書く（下記） |
| `restore` | 同上 | Pending deletion → **Archived**（`now < deletion_scheduled_at` の間だけ。Manager が 1 人もいなければ拒否） |
| `purge_expired(now)` | Backend の Janitor だけ（Actor なし） | `now >= deletion_scheduled_at` の Pending deletion → Deleted。Member と招待の行を全て削除 |

- 遷移の表は `domain.plan_transition` にあり、`tests/test_projects_domain.py` が 5 操作 × 4 状態の全 20 通りを固定しています。**すでにその状態にある操作は成功して何も書きません**（`updated_at` も 30 日も動かない）。それ以外の組み合わせは `IllegalTransitionError` です。
- Archived は読み取り専用（Policy: `project.read` と Lifecycle だけ）、Pending deletion は Lifecycle だけです（Member のアクセスは止まります）。Deleted は全ての操作で「存在しない」です。
- Delete 開始は `confirm_name` が Project 名と**完全に一致**しなければ `ConfirmationMismatchError`（認可の後に検査するので、権限のない人には名前の一致を教えません）。
- Purge は **`now >= deletion_scheduled_at`** から（復元は `now < deletion_scheduled_at`。同じ瞬間に両方が真にはなりません）。1 回の Transaction で、期限の古い順に最大 `batch_size`（1〜500、既定 50）件を `FOR UPDATE SKIP LOCKED` で選び、各 Project の Member と招待を全て削除して墓石にします。
  Lock 中の Project は待たずに飛ばし、`has_more` は「まだ期限の来た Project が残っている」（Lock 中を含む）ことを示します。二重に呼んでも安全です。Scheduler は含みません（別の Issue）。
- **他の領域のデータは、この Issue では消しません。** Chat、Memory、Task、Repo の紐付け、調査結果の `project_id` は素の UUID で、各領域の Service が `PurgeResult.purged` の ID を使って消します（各 Issue へ引き継ぎます）。
  調査結果（Evidence / Claim Provenance、Research Scratch）の扱い（消す・残す・匿名化）は Issue [#88](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/88) / [Decision 0028](../../docs/decisions/0028-project-deletion-research-data.md) が決め、`ProvenanceStore.purge_projects` / `ScratchStore.purge_projects` が消します（上の各節）。GitHub、Repo の登録（`RepositoryService.purge_projects`、PAW-027）も同じ分担です。
  GitHub、Local checkout などの外部資源は消しません（要件）。

### Delete 開始時の Task 停止（Outbox と Processor）

要件は Delete 開始の時点で「実行中Taskをsafe-stop」「新規Agent Task停止」と定めます（[Decision 0008](../../docs/decisions/0008-project-membership-and-lifecycle-policy.md) の 8。2026-09-25 に承認）。
`ProjectService.begin_deletion` は Project の行を更新するだけでは Task を止められない（Task Service と Queue は別の部品で、外部の Worker は Transaction の中から止められない）ため、2 段で実現します。

1. **要求（同じ Transaction）。** `begin_deletion` が、Project の状態を変える Transaction で `project_task_stops` の行を書きます（`requested_at = now`、`processed_at = NULL`）。両方が Commit されるか、どちらも Commit されません（Test は要求の書き込みを失敗させ、Project が Active のまま残ることを確認します）。
   何も書かない再度の呼び出し（すでに Pending deletion）と、失敗した Delete 開始（確認の不一致、権限なし、状態の誤り）は行を書きません。復元してからの再度の Delete 開始は、同じ行を新しい要求にします（`requested_at` を更新し、`processed_at` を消す）。
2. **実行（Processor）。** `ProjectTaskStopper(database, task_service, task_queue)`。Orchestrator（PAW-034 の `ProjectTaskStopLoop`。[別の節](#project-削除の-sweepprojecttaskstoploop)）が、`pending_project_ids()` が返す Project のそれぞれについて `stop_project_tasks(project_id)` を、`TaskStopResult.done` になるまで呼びます。

`stop_project_tasks` の動き。

- Project が **Pending deletion**（または Purge 済みの Deleted）のときだけ、その Project の active な Task（queued / running / waiting / paused / evaluating）を、最大 `batch_size`（既定 100、1〜500）件、古い順に止めます。Active / Archived の Project（復元された、または Delete していない）には何もしません。誤った呼び出しで、生きている Project の Task を止めることはありません。
- 各 Task を **1 つの Transaction** で止めます（Issue [#83](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/83)）。`TaskService.execute` で PAW-032 の **Cancel** を発行し（Actor は `policy`、理由は固定文 `Project deletion started`）、その Transaction の中、Cancel の書き込みの後・Commit の前に、`in_transaction` の Step が次の順に動きます。**Task の状態は直接書きません**（状態遷移表、`task_events` の履歴、Listener が全て適用されます）。
  1. Project の行を `SELECT ... FOR SHARE` で Lock し（待ちは有界。`ProjectBusyError`）、まだ Pending deletion（または Deleted）であることを確かめます。そうでなければ Command 全体を Rollback し、バッチを止めます。Lock の順序は Task の行（`execute` が最初に取る）、次に Project の行で、Gate（[Project の状態 Gate](#project-の状態-gateissue-83)）の Retry / Restart と同じです。
  2. Task の active な Queue の Entry を `TaskQueue.cancel_in` で Cancel します（Claim できなくなり、Lease を持つ Worker は失う）。
  Cancel と Entry の Cancel は、必ず一緒に Commit されるか、どちらも書かれません。間に入る隙間がないので、Process が落ちる、Error になる、Stopper が Cancel される、Restore が Commit される、のどれでも、Task と Entry は一緒に元のままです。まだ active な Task は Entry を持ち続けるため、復元された Project でも実行されます。Listener は Commit の後に動くので、Listener が Cancel されて `execute` が例外になっても、Cancel と Entry の Cancel は Commit 済みです。
  以前は、Cancel と Entry の Cancel が 2 つの Commit でした（Entry が先だと、復元された queued の Task が Entry を失って二度と実行されず、Task が先だと、Process が落ちたときに終了した Task に active な Entry が残りました）。その隙間を状態で整合させる処理（`_reconcile_entry`、`RECONCILE_TIMEOUT_S`）は、この 1 つの Transaction に置き換えました。
- **Cancel を使う理由。** Cancel は成果物（branch / worktree / 途中成果）を保持し、Worker は現在の Step を安全な区切りで自分で閉じられます（`finish_step`。新しい Step は始められません）。全ての active な状態で使えます。Stop Now（実行中の Step を即時に中断する緊急停止）は queued と paused には使えず、Pause は復元されない限り Resume されない Task を残します。
- **Queue の Entry も Project で掃除します（Sweep）。** Task の一覧は active な Task だけです。別の呼び出しが Task を Cancel → Restart し、新しい Attempt を enqueue すると、Processor 自身の Cancel が再開された Task を終わらせ、新しい Entry だけが終了済みの Task の後ろに残ります。ユーザーや Worker が Task を Cancel / Fail して、Entry が残ることもあります。Task が終了しているので、Task の一覧では二度と見つかりません。
  そのため、Task の停止の後に、Project の Task のうち **終了している Task** が持つ active な Entry（queued / claimed）を Project で引き（`queue_entries` と `tasks` の Join。最大 `batch_size` 件）、1 件ずつ、Project の行を `FOR SHARE` で持つ Transaction の中で `TaskQueue.cancel_in(..., only_if_task_terminal=True)` で Cancel します（Task の行も `FOR SHARE` で Lock して、**いまも終了している**ことを確かめます。一覧の後に Restart された Task の Entry は、その Task のものなので残します）。まだ active な Task の Entry は Sweep では取り消しません（その Task は次の実行で Cancel と Entry を一緒に止めます。復元されたとき実行できる Entry を残すため）。処理済みになった後に現れた Entry も、再実行の Sweep が拾います。Sweep は先に Project を読み、各 Entry の Transaction でも Project の状態を Lock の下で確かめ、Pending deletion / Deleted でなければ何もしません（復元済みの Project の Entry は残ります）。Queue の状態機械は変えません。終了済みの Task の Entry を Cancel すると、その Entry を持つ Worker は Lease を失います（Project は削除中で、Task の結果は Task の側に残るため許容）。`cancelled_entries` はこの Entry も数えます。
- active な Task が 1 つも残っておらず、Project の Task に active な Queue の Entry も無いことを、Project の行の `FOR SHARE` Lock の下で確認してから `processed_at` を書きます（Project は、その間に復元も再削除もされません）。残っているとき（件数が `batch_size` を超えた、他の書き込みと競合した、Task がまた active になった、Sweep の後に Entry が enqueue された）は要求を開いたままにし、`done` は `False` で、次の実行が残りを止めます。
- **冪等で再実行できます。** 2 回目は何も変えず（`TaskStopResult(project_id, (), 0, done=True)`）、最初の `processed_at` も変わりません。一覧と Command の間に Task が終わった場合（`IllegalTransitionError`）は数えません（Entry が残っていれば Cancel します。Task は終了済みです）。競合（`TaskConflictError`）は Task も Entry もそのまま残し、次の実行に任せます。それ以外の Error は、要求を開いたまま伝わります。
- 認可も Audit も持ちません（`purge_expired` と同じ Backend 内部の部品）。止められた Task には `task_events` の行が残ります。

Decision 0008 の 8 が記録した 3 つの窓は、Issue #83 で閉じました（方針は承認済みです）。残る制限は次のとおりです。

- **Delete 開始の後に作られた Task と Entry（Decision 0008 の 8 の 4）は、Gate が閉じます。** `create_task`・Retry・Restart・Start・`enqueue` は、Project の状態 Gate（[Project の状態 Gate](#project-の状態-gateissue-83)。必須です）を通り、書き込みと同じ Transaction で Project の行を `FOR SHARE` で Lock し、Active 以外を拒否します。Delete 開始（`FOR UPDATE`）と直列になるため、Delete が Commit された後には Task も Entry も作れず、Commit される前の書き込みは Processor が見つけて止めます。
  Gate は必須で省略できないため（[Decision 0020](../../docs/decisions/0020-project-state-gate.md)（Approved）の A）、Gate を通らない組み立ては作れません。それでも Orchestrator は Pending deletion の Project にも通常の周期で `stop_project_tasks` を呼んでください（安価で冪等な安全網です。正しさには必須ではなく、Gate をすり抜けた Task と Entry があれば Processor の再実行が止めます。Test: `test_a_task_created_after_the_deletion_began_is_stopped_on_a_rerun`、`test_an_entry_of_a_finished_task_is_found_by_project_on_a_rerun`）。Orchestrator が呼ぶことは、PAW-034（[#30](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/30)）の受け入れ条件に追記済みです。
- **Restore との競合（Decision 0008 の 8 の 5）は、閉じました。** 1 回の呼び出しは、最大 `batch_size`（既定 100）件の Task（Sweep は Entry）を 1 回の読み取りで一覧してから 1 件ずつ止めますが、**各 Task の停止が Project の行の `FOR SHARE` の下**にあります。Restore（`FOR UPDATE`）は、その Commit を待つか、先に Commit されます。先なら、その Task の停止は Project が生きていると見て Rollback され、バッチは止まります。後なら、Task は Project がまだ Pending deletion の間に Entry と一緒に Cancel されています。Project が Archived の間に Cancel される Task は、ありません。
  Restore の前に止めた Task と Entry は止まったままで（Project が Active に戻ったあと Restart できます。Restore の復元先は Archived で、Archived は新しい作業を受け入れないため、Manager が Unarchive してからです。[Decision 0020](../../docs/decisions/0020-project-state-gate.md)（Approved）の B）、Restore の後の Task と Entry には触りません。復元された Project の要求は意味を失ったものとして処理済みになり、`done` は `True` です。Restore の後にもう一度 Delete が始まった Project は、状態を見るので止め続けます。Lock は Stopper の Transaction ごとに 1 つで、接続は 1 本です（Task Service と Queue は、その Transaction の Session を使います）。Listener は Commit の後に動くので、Restore が Listener を待つことはありません。Test: `test_a_restore_after_the_check_and_before_the_cancel_cancels_nothing`（旧実装で失敗します）、`test_a_restore_during_the_stop_of_a_task_waits_for_its_commit`、`test_a_restore_between_two_tasks_stops_the_batch`、`test_a_restore_after_the_ids_were_listed_cancels_nothing`、`test_a_restore_between_two_stray_entries_stops_the_sweep`、`test_a_restore_after_the_stray_entries_were_listed_cancels_none`、`test_a_project_that_is_deleted_again_keeps_being_stopped`。
- **Cancel と Entry の Cancel の間の隙間（Decision 0008 の 8 の 8）は、閉じました。** (a) Cancel の後・Entry の Cancel の前に別の呼び出しが Task を Restart して、再開された Task が Entry を失う窓は、2 つを 1 つの Transaction にしたため起きません。Restart は Task の行の Lock が要り、Stopper の Transaction が Commit まで持つので、Restart はその後に動きます（再開された Task は Entry のない queued の Task になり、Project が削除中なら次の実行が止めます）。終了済みの Task の Entry を Cancel する Sweep は、条件つきの Cancel が Task の行を `FOR SHARE` で Lock して確かめるので、先に Commit された Restart の Entry を残します。Test: `test_a_restart_right_after_the_cancel_keeps_the_entry_it_enqueues`（旧実装で失敗します）、`test_a_restart_during_the_stop_waits_for_it_and_is_stopped_later`、`test_a_restart_after_the_sweep_listed_the_entry_keeps_the_entry`。
  (b) 2 つの Commit の間で Process が落ち、次の実行の前に Restore が Commit されて、`cancelled` の Task に active な Entry が残る窓は、Commit が 1 つなので起きません（DB の Trigger で Entry の Cancel だけを失敗させる Test が、旧実装では `cancelled` の Task と active な Entry を残すことを確認しています。`test_a_cancelled_task_never_keeps_an_active_entry_after_a_restore`、`test_a_failing_entry_cancel_takes_the_cancel_with_it`）。
- **残る制限。** Queue は、Task が終了していることを理由に Entry を Claim のときに飛ばしません（Issue #83 の受け入れ条件はその Claim か条件つきの Cancel のどちらかで、条件つきの Cancel と 1 つの Transaction を選びました。Claim の Filter は Project の状態で決めます）。ユーザーの Cancel や Worker の Fail が終了した Task に残した active な Entry は、Sweep（削除中の Project）、Orchestrator（PAW-034）の掃除、または Restart が拾うまで残ります。Archive の時点で受け入れ済みの作業は、Claim と Start が Project の状態を確かめるので、Active に戻るまで始まりません（実行中の Task は止めません。[Decision 0020](../../docs/decisions/0020-project-state-gate.md)（Approved）の C）。
- `tasks` の `(project_id, state)` の Index（Migration `0083`、`ix_tasks_project_id_state`）を追加しました。Task の一覧と「active な Task があるか」の確認は、この Index を使います（文の中の状態は SQL の文面へ書くので、Prepare された文の Plan でも使えます。`tests/test_tasks_project_index.py` が Plan を確認します）。

### Membership（招待制）

- **誰も自分では入れません。** Manager が `invite_member(project, user, role)` で招待し（存在して `active` の User だけ）、招待された人が `accept_invite` で受諾して Member になります。`decline_invite` は行を削除します。System の Owner / Admin も、招待されなければ入れません。
- 招待は **14 日**（`domain.invite_expiry`）。`invite_expires_at` ちょうどからは受諾できません（`InviteExpiredError`）。期限切れの招待は、再度の `invite_member` で置き換わります。有効な招待がある人、Member の人への再招待はエラーです（期限を更新しません）。
- 招待された人は `list_my_invites` で自分宛ての有効な招待を見られます（Project 名、Role、期限）。受諾するまで、Project も Member 一覧も見えません（`roles_of` にも入りません）。
- Manager は `remove_member`（招待の取り下げも）、`change_role` で Member を管理します。**最後の受諾済み Manager は、退出・削除・降格できません**（`LastManagerError`。招待中の Manager は数えません）。
  例外は、Pending deletion の Project からの `leave_project`（削除中なので許可）です。その場合、Manager のいない Project の復元は `NoManagerError` で拒否されます。
- 1 Project の Member と有効な招待の合計は 200 までです（`MemberLimitError`）。
- Member の一覧は Member 全員が見られます（`project.read`）。有効な招待の一覧は Manager だけです（`project.members.manage`）。

### 認可と Audit

| 方法 | 操作 |
| --- | --- |
| `Authorizer`（Capability を Audit に残す） | `get_project`、`list_members`（`project.read`）、`list_invites`、`invite_member`、`remove_member`、`change_role`（`project.members.manage`）、`rename_project`、`set_description`（`project.settings.manage`）、`archive`、`unarchive`、`begin_deletion`、`restore`（`project.lifecycle.manage`） |
| `Authorizer`（**判定を先に行う**。[自分の Membership の操作](#自分の-membership-の操作作成招待への応答退出decision-0022)） | `create_project`（`project.create`）、`accept_invite`、`decline_invite`（`project.invitation.respond`）、`leave_project`（`project.leave`） |
| 本人確認だけ（Audit を書かない） | `list_projects`、`list_my_invites`（Actor 自身の行を読むだけ）。`system_role` が Owner / Admin / User の `Principal` だけ（`SYSTEM` は拒否） |
| Backend 内部（Actor なし） | `purge_expired`（Janitor）、`roles_of`（`Principal.project_roles` を作る PAW-022 用） |

- **`Principal.project_roles` を信用しません。** Service は、Actor の Role を同じ Transaction で `project_members` から読み直し（受諾済みの行だけ）、それを使って `Authorizer` に渡す `Principal` を作り直します。
  Member から外された後の古い `Principal`、自分で Manager と申告した `Principal`、招待中なのに Manager と申告した `Principal` は、効きません。`system_role` と `user_id` だけを呼び出し側から受け取ります。
- **存在を明かしません。** 認可で拒否され、かつ Actor が受諾済みの Member でないときは、存在しない Project と同じ `ProjectNotFoundError` です（Audit は Authorizer が書きます）。Owner / Admin が Lifecycle 以外を試みた場合も同じです。
  Member への拒否は、状態のため（Archived の変更、Pending deletion の閲覧）は `ProjectStateError`、それ以外は `ProjectPermissionDeniedError`（`reason` は固定の Reason Code。`audit_unavailable` は API 層が 503 にします）です。
- **一覧は自分の Member の行だけ**です（Owner / Admin も同じ）。Pending deletion の一覧は、復元できる Manager の Project だけです。`list_projects` に Owner / Admin が全 Project を探す機能はありません（Decision 0008）。ID を探す手段は、`admin.projects.manage` の `list_all_projects` で、Issue [#84](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/84) が追加しました（下の「管理者向けの全 Project 一覧」）。
- Audit の行は「判定」を記録します。許可された操作が後から失敗しても（規則の違反、DB の Error）、Audit の行は残ります。
- `Scope.SELF` の Capability（`chat.use`、`memory.use` など）は、今も Member 資格と Project の状態を見ません。Membership の Table と `roles_of` を用意しただけで、絞り込みは Project の Chat や Memory を実装する Issue が行います。

### 自分の Membership の操作（作成・招待への応答・退出。Decision 0022）

Project の作成、自分宛ての招待の受諾・辞退、退出は、PAW-026 では Capability がなく、本人確認だけで許可して Audit に残しませんでした（[Decision 0008](../../docs/decisions/0008-project-membership-and-lifecycle-policy.md) の 5。暫定の作りとして承認）。
Issue [#82](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/82) で、Authorizer を通し、Audit を `REQUIRED` で残すようにしました。方針は [Decision 0022](../../docs/decisions/0022-project-lifecycle-capabilities.md)（**Approved**、2026-09-26。`Supersedes` は Decision 0008 の 5「Capability を持たない操作（暫定の作り）」の置き換えです。Decision 0004 は、委任不可の一覧と `Scope.SELF` の対象を拡張するだけで、ほかは変えません。承認済みの 0004 と 0008 は書き換えていません）です。

| Capability | Scope | 持つ人 | 委任 | Audit | 操作 | Audit の行（`resource_kind`、`project_id`） |
| --- | --- | --- | --- | --- | --- | --- |
| `project.create` | `SYSTEM` | Owner / Admin / User | 不可 | `REQUIRED` | `create_project` | `system`、なし（Project はまだない） |
| `project.invitation.respond` | `SELF` | 同上 | 不可 | `REQUIRED` | `accept_invite`、`decline_invite` | `project_invitation`、対象の Project |
| `project.leave` | `SELF` | 同上 | 不可 | `REQUIRED` | `leave_project` | `project_membership`、対象の Project |

- **判定は、状態を変える前に行います。** Actor と引数の検査の後、時計の読み取り・Transaction・Project の行の Lock・行の読み取りより**前**に Authorizer を呼びます。拒否や Audit の書き込みの失敗は何も変えず、Project や招待の存在も明かしません
  （存在しない Project でも、`system` identity は同じ `ProjectPermissionDeniedError` です）。Audit の書き込みは、Project の行の Lock を持つ間には行いません（他の操作は Lock の下で判定します）。
  `accept_invite` は、期限の判定に使う時刻を、判定の**後**に読みます（Audit の書き込みに時間がかかっても、期限切れの招待が有効に見えません）。
- **許可も拒否も 1 回ごとに 1 行。** 記録できなければ許可を拒否にします（`ProjectPermissionDeniedError` の `reason` は `audit_unavailable`。API 層は 503 にします）。何も変わりません。
  認証されていない Actor（`Principal` でないもの）は `unauthenticated` で、Database に書きません（Log だけ）。引数が不正な呼び出しは、判定の前に `InvalidProjectInputError` になり、行を書きません。
- **Audit の行は「判定」を記録し、操作の結果は記録しません。** 許可された試行が規則に拒否されても（招待がない、期限切れ、最後の Manager、Lock の Timeout）、`allow` の行が残り、何も変わりません。
  状態が変わったのに `allow` の行がない、ということは起きません（Test: `tests/test_projects_self_service_audit.py`）。要件の Audit の最低項目にある `result` は、この Schema（Decision 0004。`decision` と `reason`）にはなく、この Issue では足していません。
- **`Scope.SELF`** の 2 つは、Project の状態と Actor の Role を見ません。Archived、Pending deletion の Project からも退出できます（Decision 0008。Pending deletion の最後の Manager の退出を含む）。
  行があるかどうかは、これまでどおり Transaction（Project の行の Lock の下）で判定し、なければ `InviteNotFoundError` / `ProjectNotFoundError` です。「最後の受諾済み Manager は退出できない」（`LastManagerError`）と、招待の状態（期限など）の判定は変えていません。
- 受諾と辞退は同じ `project.invitation.respond` で、Audit の `action` では区別できません（分ける案は Decision 0022 で問い、採らないと決めました）。`project.create` の行は、作成された Project を指しません（作成の前に判定するため。`projects.created_by` と `created_at` で分かります）。
- **Agent は 3 つとも使えません**（`delegable=False`）。Grant に書いてあっても、委任元が持っていても `agent_capability_forbidden` で拒否され、Agent の ID 付きで Audit に残ります（Test: `tests/test_authz_project_membership.py`、`test_projects_self_service_audit.py`）。
- `list_projects` と `list_my_invites` は、Actor 自身の行を読むだけなので、本人確認のままです（Capability を足す案は Decision 0022 で問い、足さないと決めました）。
- 旧い契約（Audit に残らない、Audit が止まっても動く）を確かめていた 5 つの Test（`test_projects_service_members.py`、`test_projects_service_access.py`）は、新しい契約（1 行の `allow`、Audit 停止で拒否）に書き換えました。

### 管理者向けの全 Project 一覧（Issue #84）

[Issue #84](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/84) で追加しました（Migration も Table もありません）。`list_projects` は自分が Member の Project だけを返すので、Owner / Admin は、ID を知らない Project（たとえば削除待ちで、復元できる Manager が見つからない Project）を探せませんでした（Decision 0008 の 6）。
`ProjectService.list_all_projects(actor, *, status=None, limit=50, cursor=None)` が、それを `admin.projects.manage`（Owner / Admin。[Decision 0004](../../docs/decisions/0004-rbac-capability-and-audit-policy.md)）で探せるようにします。**Member であることは要らず、見ません。** 既存の `list_projects`（Member だけ）は変えていません。

```text
list_all_projects(actor, status, limit, cursor)
  1. actor が Principal でない（None、Token、Agent の Grant など）      -> ProjectPermissionDeniedError(unauthenticated)   Audit なし
  2. 引数（status → limit → cursor の順）が不正                          -> InvalidProjectInputError                        Audit なし
  3. Authorizer.authorize(actor, admin.projects.manage, project_list_<filter>)   Audit REQUIRED: 判定を 1 行書く
       拒否（User、system の identity）                                   -> ProjectPermissionDeniedError(reason)            拒否の行が 1 つ
       Audit が書けない                                                   -> ProjectPermissionDeniedError(audit_unavailable) （API 層が 503）
  4. 許可されたときだけ、DB の Transaction を 1 つ開いて projects を SELECT する（1 文）
```

Authorizer を、DB の接続を取る**前**に呼びます。拒否された呼び出しと、Audit を書けない呼び出しは、`projects` を 1 行も読みません（`test_projects_admin_access.py` は、DB URL のない `Database` の上で Service を動かし、`DatabaseNotConfiguredError` でなく認可の Error が返ることで、これを確かめます）。

#### 返す値（Project の中身は返さない）

`AdminProjectPage(projects, next_cursor)`。`projects` は `AdminProjectSummary` の並びで、**次の 5 つだけ**を持ちます。

| Field | 内容 |
| --- | --- |
| `id` | Project の ID（管理操作 `archive` / `restore` / `begin_deletion` の入力） |
| `name` | Project 名（要件の受け入れ条件に含まれる） |
| `status` | `active` / `archived` / `pending_deletion` |
| `created_at` | 作成時刻 |
| `deletion_scheduled_at` | 削除待ちの期限（この時刻の前は復元でき、この時刻から Purge の対象。削除待ち以外は `None`） |

説明（`description`）、作成者、Member、招待、Chat・Memory・Task・Repository など他の領域の中身は、**Field として存在せず、SQL も読みません**（Decision 0004: 管理に必要な操作と、中身の閲覧は別）。`store.list_projects_page` は `projects` の 5 列だけを SELECT し、他の Table を JOIN しません。
`tests/test_projects_admin_grants.py` は、この 5 列の `SELECT` だけを持つ Role（他の列・Table には何も持たない）で一覧を動かして、このことを確かめます（`description` を SELECT に足す変異は、この Test が検出します）。
**Deleted（墓石）は載せません。** Decision 0008 は Deleted の Project を全ての操作で「存在しない」としており、`list_projects` も墓石を返さないためです（`status` に `deleted` は指定できません）。

#### 認可と Audit

- **許可:** `admin.projects.manage`（Owner と Admin）。Project の Manager でも、Member の全 Project の Manager でも、`project_roles` を持っていても、User には許可されません（`system_role` だけが決めます）。Agent は許可されません: Agent は `Principal` でなく（この Service を呼べません）、`admin.projects.manage` は委任できない Capability なので、Owner の代理の Agent も Authorizer が拒否します（`agent_capability_forbidden`）。
- **Audit は `REQUIRED`（Decision 0004）。** 1 回の呼び出し（1 ページ）に、Authorizer の `audit_events` の行がちょうど 1 つ残ります: Actor の ID と Role、`action = admin.projects.manage`、判定（`allow` / `deny`）と理由、`resource_kind`。Audit が書けなければ、許可は拒否になり（`audit_unavailable`）、一覧は返りません。
- **Filter は `resource_kind` に残します。** `audit_events` に Filter の列はなく、Table を変えないため、`resource_kind` が Filter を表す閉じた 4 つの語です: `project_list_all`（Filter なし）、`project_list_active`、`project_list_archived`、`project_list_pending_deletion`。
- **結果は残しません。** 行の `resource_id` / `project_id` / `repo_id` は空で、Project の ID・名前・件数・Cursor・`limit` は書きません（`test_projects_admin_list.py` が実 DB の行を読んで確かめます）。
- 拒否と、Audit の失敗の Error は、`reason` が固定の Reason Code で、入力や結果を含みません。引数が不正な呼び出しと、`Principal` でない呼び出しは、判定をしないので行を書きません（他の Method と同じ順序です）。
- 許可された後に DB の Error が起きても、Audit の行は残ります（Audit は判定を記録します）。

#### ページング（Keyset）と応答の上限

- **1 ページは最大 200 件**（`limit` は 1〜200、既定 50）。1 件は 5 つの Field だけで、名前は最大 100 文字なので、応答の大きさは有界です。`limit + 1` 件を読み、超えた分で「次のページがあるか」を決めます（空のページは返りません）。
- **並びは `created_at` の新しい順、同じ時刻は `id` の降順**で、全順序です（`list_projects` の並びの同時刻は `id` の昇順で、こちらは異なります）。
- **Offset でなく Keyset**です。次のページは「最後に返した `(created_at, id)` より後の行」で、`(created_at, id) < (cursor)` の行値比較です。ページの間に Project が作られても、状態が変わっても、Purge されても、**同じ行が 2 回出ることも、元からあった行が飛ばされることもありません**（Offset なら、先頭側への挿入で最後の行が次のページに重なります。`test_projects_admin_list.py` は同じ変更で Offset が重複することを対照として確かめています）。
- **保証しないこと:** Cursor の位置より**新しい**側（すでに通り過ぎた側）に後から入った行（新しく作られた Project、同時刻で `id` が大きい行）は、その走査には出ません。新しい走査の先頭に出ます。`created_at` は Service の Clock が付けるので、Transaction の順序と一致するとは限りません（Commit が遅れた古い時刻の行は、その時刻を通り過ぎた走査には出ません）。古い側に入った行は、走査がそこに届いたときに出ます。
- **Cursor は不透明です。** 呼び出し側は、前のページの `next_cursor` をそのまま返します（作らず、読まず、Filter を変えて再利用しません）。中身は `1.<filter>.<created_at のマイクロ秒>.<id>` を Base64URL（Padding なし）にした最大 99 文字の ASCII です（`cursor.py`）。
- **Cursor は敵対的な入力として検証します。** 厳密な `str`、99 文字以内、Base64URL の文字だけ、正規の Base64、決まった形の ASCII、`<filter>` が呼び出しの Filter と一致（別の Filter の Cursor は使えません）、表せる時刻、正規の UUID のどれかが崩れると `InvalidProjectInputError`（Field は `cursor`、`InputProblem` は `not_a_string` / `too_long` / `invalid_cursor`）で、値は Error に含みません。DB へは 2 つの型付き Parameter として渡すだけで、Cursor の文字列が SQL に入ることはありません。署名はしません（一覧を全部読める人に、位置以外を渡さないため）。
- **Index は足していません。** 10 万件の Project を入れた実 DB（PostgreSQL 18、ANALYZE 済み）で、1 ページ（51 件）は先頭で約 14 ms、途中のページで約 12 ms、`archived` の Filter 付き（201 件）で約 5 ms でした（`projects` の Sequential Scan と上位 N 件の並べ替え。1 回の測定で、負荷のかかった環境では未確認）。想定する規模（個人・小さなチーム）の Project の数は 10 万よりずっと少ないため、Migration `0084` は作っていません。1 ページの費用は Project の総数に比例し、全ページの走査は総数の 2 乗に比例するので、数十万を超える規模になれば `(created_at DESC, id DESC)` の Index（`status <> 'deleted'` の部分 Index）を足してください。

#### 入力の検証

Method の全ての引数を、DB にも Authorizer にも触れる前に検証します（`test_projects_admin_access.py` が引数ごとに不正な値の表で確かめます）。`status` は `None`、`ProjectStatus` の Member、またはその値の厳密な `str`（`"archived"`）で、Member に正規化します（`"ARCHIVED"`、前後の空白、`bool`、`str` の Subclass、`deleted` は拒否）。`limit` は `bool` でない `int` の 1〜200。`cursor` は `None` か上の形の `str`。未知のキーワード引数は `TypeError` です。

#### HTTP の Endpoint

`GET /api/v1/admin/projects?status=&limit=&cursor=`（Issue #184。`require_capability(Capability.ADMIN_PROJECTS_MANAGE)` の Guard の後に `list_all_projects` を呼ぶ）。Guard の判定も Audit に 1 行残るので、1 回の呼び出しで `admin.projects.manage` の行は 2 つになります（Decision 0066 の 1、Approved）。応答は `{projects: [{id, name, status, created_at, deletion_scheduled_at}], next_cursor}` です。

#### 制限と未確認の点

- Filter は `resource_kind` の語で残しています。Cursor と `limit` を Audit に残す場合は、`audit_events` の Schema を変える別の判断です。
- `system_role` は、他の Method と同じく、呼び出し側（認証の層）が作った `Principal` の値を使います。Owner / Admin から降格された直後の古い `Principal` が、Session が更新されるまで一覧を読める可能性は、PAW-022 の Session の設計に依存します（Service は DB から読み直しません）。
- 一覧の読み取りは 1 文の Snapshot で、Lock を取らず、待ちません（`test_the_read_does_not_change_anything_or_wait_for_a_lock`）。`READ COMMITTED` の PostgreSQL 18 でだけ確認しました。
- 一覧に載る `name` は Project の名前で、機微な文字列を含みうる可能性はあります（要件が名前を含めるためです）。一覧を表示する側で扱ってください。

#### Test

`tests/test_projects_admin_cursor.py`（Cursor の符号化と、敵対的な入力の表・乱数の Fuzz。DB なし）、`test_projects_admin_access.py`（Actor・引数の表・拒否・Audit の Fail-closed。DB URL のない `Database` で「DB を読まない」ことを確かめる）、
`test_projects_admin_list.py`（実 PostgreSQL: 全 Project、状態、削除待ちの期限、Deleted の除外、Keyset の安定（ページの間の挿入・削除・状態変更・同時に走る Writer）、Audit の行）、`test_projects_admin_grants.py`（Application の Role で上の Test を全て実行し、`projects` の 5 列の `SELECT` だけを持つ Role でも一覧が動くこと）です。
実装の変異 23 個（並びの向き、`id` の向き、行値比較の等号、`id` を落とす、Deleted を含める、Filter の無視、`limit + 1` の先読み、Cursor を先読みの行から作る、認可を外す、別の Capability、Filter を Audit に残さない、Cursor の Filter・正規形・長さ・時刻の範囲・型・先頭の 0・大文字の UUID の検証を緩める、`deleted` の Filter、`status` の大文字小文字、`limit` の検証、認可の前の引数の検証の順序、`description` を SELECT に足す）を、すべて Test が検出しました。

### HTTP の API（Issue #184、Decision 0066 Approved）

`paw_backend/api/v1/projects.py`。Web の プロジェクト の画面（PAW-061、`apps/web/src/projects/api.ts`）が使います。振る舞いは `ProjectService` と `RepositoryService` にあり、Route は変換と、画面の一覧・詳細の組み立てだけをします。`create_app` は Database があるとき `app.state.projects` / `app.state.repositories` を作ります（ないときは 503 `projects_unavailable`）。

| Route | Guard（Capability） | Service |
| --- | --- | --- |
| `GET /projects` | `account.read` | `list_projects`（Active・Archived・自分が Manager の Pending deletion。状態ごとに最大 1000 件、超えたら `truncated`）と、Project ごとの `list_repositories` の名前 |
| `POST /projects` | `project.create` | `create_project` |
| `GET /projects/{id}` | `project.read` | `get_project`、`list_repositories`、`list_members_named`、Manager には `list_invites_named` |
| `GET /projects/{id}/repositories`、`/members` | `project.read` | 同上の一部 |
| `POST /projects/{id}/archive`・`unarchive`・`begin-deletion`（`{confirm_name}`）・`restore` | `project.lifecycle.manage` | 同名の Method |
| `PUT /projects/{id}/members/{user_id}/role`（`{role}`） | `project.members.manage` | `change_role` |
| `POST /projects/{id}/repositories`（`source` で 4 通り） | `project.repo.add` | `register_existing` / `clone_from_github` / `create_local` / `create_github` |
| `GET /projects/{id}/repositories/{repo_id}/removal` | `project.repo.remove` | `removal_preview`（何も変えない） |
| `POST /projects/{id}/repositories/{repo_id}/remove`（`{confirm_name?}`、Body は省略可） | `project.repo.remove` | `remove_repository`（`step_up` は Session の Passkey の Step-up） |
| `GET /admin/projects` | `admin.projects.manage` | `list_all_projects` |

- **Guard**: Project の Route の Resource は、URL の ID と保存済みの Project の行の状態から作ります（`_project_of`）。Member でない User・存在しない Project・Deleted・形の正しくない ID は、どれも同じ 403 `forbidden` です（存在を教えません）。Service も自分の Transaction で同じ Capability を判定するので、`REQUIRED` の操作は Audit が 2 行になります（Decision 0058 の 3 と同じ形）。
- **表示名**: `list_members_named` / `list_invites_named` は `list_members` / `list_invites` と同じ認可・並びで、その Project に Membership の行がある User の `login_name` だけを同じ Transaction で読みます（`store.login_names_of_members`）。招待は Session の Role が Manager のときだけ読みます（`project.members.manage` は `REQUIRED` なので、開くたびに Audit が 1 行残ります）。
- **Repository の登録**は Request の中で git を動かします（Clone は Policy の Timeout、既定 900 秒まで）。git は `create_app(git_runner=...)`、GitHub に作る経路と Private の Clone は `create_app(gh_runner=...)` を渡したときだけ使えます（ないと 503 `github_unavailable`）。
- **Error** は Service の型から固定の `code` と Message に変えます（Decision 0066 の 6 の表。Message に入力・Path・git の出力は入りません）。
- **Repository を外す**（Issue #364、[Decision 0107](../../docs/decisions/0107-remove-repository-from-project.md) の 8）: 下見は `repository`（`removed_at` つき。外した後も読める）、`blocking_tasks`（最大 20 件の `{id, title, state}`）と `blocking_total`、`working_copies`（Checkout ごとの `checkout_id`・`user_id`・持ち主の `login_name`・`managed`・`state`・消す予定か `to_delete`。Path は出さない）、`requires_confirm_name`・`requires_step_up` を返します。実行は `repository` と、`working_copies` に Checkout ごとの `outcome`（`removed`・`absent`・`kept`・`failed`）と `failure`（`changed`・`partial`・`mount_point`・`rejected`・`ssh_unavailable`・`account_unavailable`・`unsupported`・`error`）を足して返します。`failed` の Checkout は行が残り、同じ `POST` の繰り返しがやり直します。作業コピーを消すときは `confirm_name` が名前と完全に一致しなければ 422 `confirmation_mismatch`、Session に Passkey の Step-up がなければ 403 `step_up_required`（Password の Step-up は 403 `step_up_method_insufficient`）で、どちらも何も変えません。Step-up の拒否は `project.repo.remove` の `deny`（`resource_kind` は `repository`、理由は Error の `code`）として Audit に残します。Step-up は Service の 1 つ目の Transaction の中で確かめます。使っている Task があれば 409 `repository_in_use` で、`error.data` に `blocking_tasks` と `blocking_total` を載せます（Message は固定で、Task の題名は `data` の中だけ）。Archived の Project は Guard の 403 `forbidden`、Project にない Repository は 404 `not_found` です。
- **Member でない Owner / Admin には件数と状態だけ**（人間の判断、2026-12-08。Decision 0004「管理は閲覧ではない」）: 呼び出した人がその Project の承認済みの Member でない（System Role の規則で外している）とき、下見・実行・409 の `data` は `redacted: true` で、Task の `title` と作業コピーの持ち主（`user_id`・`login_name`）を `null` にします。Task の `id`・`state`・`blocking_total` と、作業コピーの `checkout_id`・`managed`・`state`・`to_delete`・`outcome`・`failure` は残します。Member（Owner / Admin で Member でもある人を含む）は `redacted: false` で全部を見ます。Member かどうかは、その Request で Session が保存から読んだ Membership（Policy の判定と同じ）です。
- 入れていない操作（招待と User の検索、招待への応答、退出、Member の削除、名前・説明の変更、ACL の変更、作業コピー）は Decision 0066 の 8 です。
- Test: `tests/test_projects_http.py`（実 PostgreSQL。一覧・詳細・ACL Override・招待の見え方、Member でない User と存在しない Project の 403 と何も漏れないこと、Viewer / Contributor の拒否、Lifecycle、Admin の復元と一覧の Paging、役割の変更と最後の Manager、登録の 4 通りの変換と Error）、`tests/test_repositories_remove_http.py`（実 PostgreSQL と実 Session。下見が何も変えないこと、外す・繰り返し・作業コピーごとの結果、使っている Task の 409 と一覧、名前の不一致、Passkey の Step-up と Password の Step-up の拒否と Audit、Contributor・Viewer・Member でない人・ない Project・Archived の 403、Member でない Admin（下見・409・実行で `redacted` と題名・持ち主が出ないこと）と Member の Admin（全部が出ること）、他の Project の Repository の 404、Body の検証、Error に名前・入力・Path が出ないこと）。

### 同時実行

- Project を変える操作（設定、Member、Lifecycle、Purge）は、Transaction の最初に **Project の行を `SELECT ... FOR UPDATE`** で Lock し（待ちます）、それから存在・認可・規則を評価します。1 Project の変更は直列になり、
  2 人の Manager が同時に退出しても、最後の 1 人は残ります（`tests/test_projects_concurrency.py`）。Lock 待ちは `lock_timeout_ms`（既定 3000、1〜60000）で `ProjectBusyError` になります。読み取りは Lock も待ちもしません。
- `Authorizer` の呼び出しは、この Lock を持ったまま行います（Audit の書き込みは Authorizer の Timeout で有界）。ただし `create_project`、`accept_invite`、`decline_invite`、`leave_project` は、Lock と Transaction の前に判定します（上の「自分の Membership の操作」）。
- Task 停止の Processor は、Task の Command を Project の行の Lock なしで（Task Service 自身の Transaction で）実行し、要求を完了にする最後の短い Transaction だけ Project の行を `FOR SHARE` で Lock します（Lifecycle の操作は `FOR UPDATE` なので互いに待ちます。待ちは同じ `lock_timeout` で `ProjectBusyError`）。
- Clock は 1 回の操作で 1 度だけ読みます（`validate_instant`）。

### 上限と入力の検証

Project 名は 1〜100 文字（前後の空白は除き、内側は保持）、説明は 2000 文字まで（空・空白だけは「なし」）。長さは Unicode の Code Point で数えます。制御文字（名前は改行・Tab も）、Surrogate、行・段落の区切り、双方向の書式制御文字は拒否します。
ID は `UUID` か正規の文字列だけです。Role と Status は Enum の Member だけで、`"manager"` の文字列は受け付けません（`bool` は `int` でなく、naive な `datetime` は時刻でもありません）。
`list_projects` の `limit` は 1〜200（既定 50）、`offset` は 0〜100000。Error の Message は固定文字列で、入力の内容・ID・DB の Message を含みません。DB の Error（接続断など）は加工せず伝わります。

### 他の領域との関係

`tasks`（PAW-032）、Memory（PAW-040）、Research Scratch（PAW-050）などの `project_id` は素の UUID のままで、この Issue はそれらの Table を変えません。**後の Migration で外部キーを付けるには:**
Project を持たない孤児の行がないことを確認し、`ALTER TABLE <table> ADD CONSTRAINT fk_<table>_project_id_projects FOREIGN KEY (project_id) REFERENCES projects (id) NOT VALID` の後に `VALIDATE CONSTRAINT`（長い Lock を避けるため）。
`ON DELETE` は `RESTRICT` を勧めます（Project の行は削除しないので、実際には働きません）。Purge では行が消えないため、他の領域の削除は各領域の Service が `PurgeResult.purged` を使って行います。

### 実装の由来

`domain.py`（7 関数）と `store.py`（20 関数）は、仕様（Docstring と `tests/test_projects_*.py`）を先に書き、関数の本体を別の実装者に埋めさせる設計です。Model、Migration、権限、`validation.py`、`service.py` は仕様の作者が実装しています。
**最終的な実装は Claude の参照実装です。** ローカルの Qwen3-Coder-30B-A3B に、27 関数の実装を 2 回（各約 265 回の Tool 呼び出し）任せましたが、収束しませんでした（1 回目は `domain.py` の書式を壊し、`store.py` は未着手、2 回目は `domain.py` の Test の約半数が通らないまま、`store.py` に届きませんでした）。
AGENTS.md のとおり、同じ失敗を繰り返したのでエスカレーションし、仕様の Docstring を保ったまま、Claude の参照実装（変異 38 個をすべて Test が検出）に置き換えています。ローカルモデルの成果物は、最終物に含まれていません。
レビューの指摘（Delete 開始時の Task 停止）への対応で足した `store.py` の 9 関数（4 回目のレビューで Project から Queue の Entry を引く 2 関数、6 回目のレビューで Task が終了しているかを読む 1 関数を追加）、`task_stop.py`、`transaction.py` とその Test は、最初から Claude が書いています（ローカルモデルは関与していません）。Test は変異 15 個（要求を書かない、別 Transaction に移す、完了を確認せずに記録する、完了の確認を Project の Lock の外で行う、生きている Project の Task も止める、Queue を取り消さない、他の Project の Task を含める、終了した Task を active と数える、全 Error を握りつぶす、再度の要求を上書きしない、`processed_at` を上書きする、Stop Now を使う、理由を落とす、並びと件数の上限を外す）をすべて検出しました。4 回目のレビューの Sweep には変異 6 個（Sweep を外す、`processed_at` の前の Entry の確認を外す、Sweep が Project の状態を見ない、Sweep の件数の上限を外す、Entry を Project で絞らない、claimed の Entry を数えない）を足し、すべて検出しました。5 回目のレビューの Restore 対応（`_is_stopping`）には変異 5 個（Task の読み直しを外す、Sweep の読み直しを外す、最初の 1 件だけ読み直す、Deleted を停止の対象から外す、Entry と Cancel の間でも止める）を足し、すべて検出しました。6 回目のレビューの順序と整合には変異 5 個（整合を外す、整合が状態を見ずに Entry を Cancel する、整合の Error が元の Error を隠す、整合の時間制限を外す、Sweep が active な Task の Entry も Cancel する）を足し、すべて検出しました（順序を戻すと新しい Test の 13 個が失敗します）。 Issue #83 では `store.py` に `get_project_status_for_share`（Gate が読む `status` だけ）を足し、`is_task_terminal` と `task_stop.py` の `_reconcile_entry`、`_is_stopping`、`RECONCILE_TIMEOUT_S` を廃止しました（Cancel と Entry の Cancel が 1 つの Transaction になり、Project は Transaction の中で Lock して確かめるため。廃止した処理の Test は、同じ性質を強い形で確かめる Test に置き換えました。Test を弱めてはいません）。Issue #83 の Gate と Transaction には変異 16 個（Gate を外す、Retry / Restart だけ外す、全 Command に Gate をかける、`enqueue` の Gate を外す、Project の `FOR SHARE` を外す、`lock_timeout` を戻さない、Archived を通す、存在しない Project を通す、条件つきの取消が Task の状態を見ない、Task の行の Lock を外す、Step を Commit の後に動かす、Step の Project の確認を外す、Cancel と Entry の Cancel を 2 つの Commit に戻す、Sweep が条件なしで取り消す、Sweep の Project の確認を外す、Sweep の一覧が active な Task の Entry も含む）を入れ、15 個を Test が検出しました（Project の `FOR SHARE` を外す変異は、Delete と書き込みの競合の Test でも別に検出されます）。残る 1 個（Sweep の一覧が active な Task の Entry も含む）は、条件つきの取消が Task の状態を確かめて残すため、結果が変わらない同等の変異です（一覧の絞り込みは二重の守りで、件数の節約のためだけにあります）。

### 制限と未確認の点

- HTTP の Endpoint、Session は含みません（PAW-022）。作成・受諾・辞退・退出は Authorizer を通り Audit に残ります（Issue [#82](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/82)、[Decision 0022](../../docs/decisions/0022-project-lifecycle-capabilities.md)。Approved、2026-09-26）。Audit は判定を記録し、操作の結果は記録しません。
- 招待を通知する仕組み（Notification、Email）はありません。招待された人は `list_my_invites` で見つけます。User の削除の流れ（Member を外す、所有権の移譲）は PAW-021 以降の Issue です。
- Purge を定期的に呼ぶ Janitor、Purge 後の他の領域のデータ削除、Task 停止の Processor を周期的に呼ぶ Loop（PAW-034 の `ProjectTaskStopLoop`）は含みません。Processor 自体は含みます（上の「Delete 開始時の Task 停止」）。Repository の紐付け（PAW-027）と Repo ACL の保存もありません。
- Project 名の一意性、Project ごとの設定（Agent Policy、Merge Policy など。要件の「New Project defaults」）、Owner / Admin の全 Project 一覧は PAW-026 には含まれず、Issue #84 で追加しました（下の「管理者向けの全 Project 一覧」）。
- `Authorizer` の呼び出しと Project の Lock は同じ Transaction の中です（作成・招待への応答・退出を除く）。Audit の Store が遅いと、その間 Project の行の Lock が続きます（Authorizer の Timeout で有界）。
- PostgreSQL 18 の実 DB で Test しました。`READ COMMITTED` を前提に、Lock の順序（Project の行が最初）で直列化しています。他の Isolation Level では未確認です。

### Human の承認（2026-09-25）と、後続の Issue

Human は [Decision 0008](../../docs/decisions/0008-project-membership-and-lifecycle-policy.md) の各点を、推奨どおり承認しました。

1. **承認した点。** Delete 開始を Active から許し、Project 名の完全一致の入力を要求すること。復元できる人（`project.lifecycle.manage` を持つ Manager、Owner、Admin。復元先は Archived）。墓石を残す Purge。Membership のルール（辞退・退出は行の削除で履歴を持たない、`users` への Foreign Key `ON DELETE RESTRICT` を含む）。
2. **暫定値として承認した数値。** 招待の期限（14 日）、Member と有効な招待の合計（200）、Project 名（1〜100 文字）と説明（2,000 文字）。後から変えられますが、名と説明の長さは DB の CHECK 制約にも書かれているため、新しい Migration と `models.py` の変更が要ります。他の数値は Migration が要りません（Decision 0008 の「背景」）。
3. **Capability を持たなかった 4 つの操作**（作成、招待の受諾・辞退、退出）は、暫定の作りで承認されました。Capability と Audit は Issue [#82](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/82) で追加しました（[Decision 0022](../../docs/decisions/0022-project-lifecycle-capabilities.md)。Human が 2026-09-26 に承認しました。承認済みの Decision 0004 と 0008 は書き換えていません）。この作りは、0008 の暫定の作りに代わりました。
4. **Owner / Admin が全 Project を一覧する API**（管理上の Lifecycle 操作の入口）は、Issue [#84](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/84) で実装しました（Service まで。上の「管理者向けの全 Project 一覧」）。
5. **Purge 後の他の領域のデータ削除**は、各 Service が `PurgeResult.purged` を使う分担で承認されました。調査結果（Provenance・Scratch など）の扱いは、Issue [#88](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/88) で決めます。
   → [Decision 0028](../../docs/decisions/0028-project-deletion-research-data.md) で決め（Provenance と Scratch はどちらも削除）、`ProvenanceStore.purge_projects` / `ScratchStore.purge_projects` を実装しました（上の各節）。「唯一の Provenance を失う Memory」（要件の「User Memory」）は、Long-term Memory が Research のどの行もまだ参照していないため、この PR の対象外です。
6. **Delete 開始時の Task 停止**（Decision 0008 の 8）: 停止に Cancel（graceful）を使うこと、Outbox と Processor に分けることを承認しました。Delete 開始の後に作られた Task の競合を閉じる Gate（`create_task` / Retry / Restart / Start / `enqueue` が Project の行を Lock して Active 以外を拒否し、Claim が Active でない Project の Entry を飛ばす）の方針も承認され、実装は Issue [#83](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/83)（`tasks(project_id, state)` の Index を含む）で行いました（[Project の状態 Gate](#project-の状態-gateissue-83)）。Gate の適用範囲（Gate の必須化、Restore の後の Restart、Active でない Project の Claim と Start）は [Decision 0020](../../docs/decisions/0020-project-state-gate.md)（Approved、2026-09-26）で決めました。
7. **`0021` を `0026` より前に置く並び**は、Migration の実装上の順序で、統合時に確認してください。

### Test

`apps/backend/tests/test_projects_*.py`、`projects_support.py` です。標準 `unittest` だけで、`test_projects_domain.py`、`test_projects_validation.py`、`test_projects_service_validation.py` と Model の Test は DB を使いません。
それ以外は実 PostgreSQL（`PAW_TEST_DATABASE_URL`）を使い、未設定なら Skip します。時刻は注入した Clock で、速度に依存する Test はありません。
`test_projects_task_stop.py` は Task と Queue を本物の `TaskService` / `TaskQueue` で作り（SQL で読み戻す）、Delete 開始が要求を同じ Transaction で記録すること（失敗させると Project も Active のまま）、Processor が running / queued などの Task を止めて Queue の Entry を取り消すこと、冪等なこと、他の Project の Task と Active / Archived の Project の Task に触れないこと、Delete 開始の後に作られた Task を再実行で止めること、要求が「Task が残っている間は完了にならない」ことを確認します。Cancel → Restart → enqueue の競合で残る Entry が、終了済みの Task の後ろでも Project から見つかって Cancel され（claimed の Entry の Worker は Lease を失う）、Sweep の後に現れた Entry があると要求が開いたままになること、件数が `batch_size` を超えると複数回に分かれること、Sweep の途中で復元された Project の Entry は残ること、一覧の後に Restart された Task の Entry は Sweep が残すことを確認します。`InterruptedTaskCancelTest` は、Task の Cancel と Entry の Cancel が 1 つの Transaction であること（Entry の Cancel の中から見ると Task は Cancel 済みで、別の接続からは Task も Entry も元のまま）、Entry の Cancel の失敗と Stopper の Cancel がどちらも元に戻すこと（失敗の後に Restore しても、queued の Task は Entry を持ち続けて Claim される）、Commit の後の Listener の Cancel は整合が要らないこと、競合や Cancel の Error のとき Entry が残ることを確認します。Restore の Test は、6 件の Task（または Entry）の途中で Restore を Commit させ、止まったのが 1 件だけで残りの Task と Entry が queued のままであること、Stopper の Transaction の中に来た Restore は Commit まで待つこと、Delete が再び始まった Project は止め続けることを確認します。`test_task_stop_windows.py` は、3 つの窓を、旧実装にもあった継ぎ目（`TaskService.execute` の前後と、Entry の更新だけを失敗させる DB の Trigger）で再現し、旧実装で失敗して今は通ることを確認します。`test_projects_grants.py` はこれらの Test も Application の Role で実行します。

## Hybrid Retrieval

[PAW-043](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/37)（Revision `0043`）で実装しました。設計は [Memory Architecture](../../docs/MEMORY_ARCHITECTURE.md) の 12・13 節と [要件](../../REQUIREMENTS.md) の「Memory Retrieval Pipeline」に従い、
要件が決めていない数値・Score・日本語の Keyword 検索・Audit の量・部品の失敗の扱いは
**[Decision 0019（Approved、2026-09-26）](../../docs/decisions/0019-hybrid-retrieval-policy.md)** にまとめています。数値は暫定値で、`RankingPolicy`（`ranking.py`）と `limits.py` に集めてあります。
**HTTP の Endpoint はありません。** `HybridRetriever.retrieve(actor, query)` は、認証済みの `Principal` と `RetrievalQuery` を受け取ります。

| ファイル | 内容 |
| --- | --- |
| `memory/fulltext.py` | 日本語を含む全文検索の文書式（NFKC、CJK の 1 文字ごとに空白）と Query の語（`model` が Index に使うため `retrieval/` の外） |
| `retrieval/records.py` | `RetrievalQuery`（検証つき）、`RetrievedMemory`、`ConflictGroup`、`RetrievalResult` |
| `retrieval/protocols.py`、`fakes.py` | `Embedder`、`Reranker`、`RepoAclSource`、`ProjectGroupSource` の Protocol と、決定的な Fake（`HashingEmbedder`、`OverlapReranker`） |
| `retrieval/resolver.py`、`scopes.py` | 権限の解決（`Authorizer` と DB の Membership）と、その結果 `ResolvedScopes` |
| `retrieval/queries.py`、`pool.py` | SQL の Prefilter、Keyword / Vector / Relation の Query、1 Transaction で候補を読む |
| `retrieval/ranking.py`、`grouping.py` | 融合・鮮度・Score、重複・矛盾・Top-N（純粋な規則） |
| `retrieval/service.py` | `HybridRetriever`（全体の順序、System Policy、Rerank、Degrade） |
| `retrieval/stages.py`、`validation.py`、`errors.py`、`limits.py`、`candidates.py` | 部品の呼び出し（時間制限・例外の扱い）、入力の検証、型付きの Error、上限、内部 Record |

### 順序

```text
Permission / ACL（Authorizer と DB の Membership）   ← Memory を 1 行も読む前
        ↓ ResolvedScopes
System Policy を読む（shared を検索するときだけ。候補より前）
        ↓
全文検索 / Vector（それぞれ 1 つの SQL。WHERE に権限・status・鮮度と、返してよいかの条件全部）
        ↓ 融合（Reciprocal Rank Fusion）→ 上位を残す
Relation（両端が候補になれる conflicts_with）と、矛盾の相手
        ↓
Rerank（Reranker Protocol）→ 構造化 Score（confirmed・鮮度・importance・pin・Scope）
        ↓ 重複の統合 → Conflict Group → Top-N
```

- **権限は先に、SQL の WHERE に。** Keyword と Vector の Query は、`memory.acl` の条件、`status = 'active'`、鮮度を自分の WHERE に持ち、距離や順位を付ける前に読めない行を除きます（`queries.visible`）。後から絞りません。
  Scope 名は SQL に書き込み（Generic Plan でも部分 Index を使えます）、Caller の値は Bind します。Relation は**両端**が読めるときだけ読みます。Plan の Test（`test_retrieval_plans.py`）が、Sort より下の Scan に条件があり、上に権限の条件が無いことを確かめます。
- **「返してよいか」の条件も、候補の上限より前に。** 候補の一覧は上限（`keyword_candidates`、`vector_candidates`、`rerank_candidates`）で切ります。返さない行を上限の**後**で除くと、返さない行が、返す行の場所を奪います（上位が Policy に覆われた Shared Memory や Stale な Memory ばかりだと、答えが空になる）。
  そこで、後継に置き換えられた Version、`stale_policy = exclude` のときの Stale、System Policy が覆う Shared Memory も、権限と同じく候補の SQL の WHERE に入れています（`queries.visible` と `Eligibility`）。
  後継: 読める `active` な Version から `supersedes` される行は、`status` が `active` のままでも（Status の更新が遅れた不整合）候補にしません（`memory_relations` の一意な部分 Index で引きます。**読める後継だけ**が数えられ、読めない後継は結果に影響しません）。
  Stale: `stale_since`、`revalidate` の期限（`verified_at + revalidate_after`。Transaction を UTC にして 1 日を 24 時間で数える）、`repo_commit` が渡された Head と違う、を SQL で判定します（`ranking.freshness_of` と同じ規則で、`test_retrieval_eligibility.py` が行ごとに突き合わせます）。
  System Policy: Policy を**候補より前に**読み（Shared を検索するときだけ）、`policy_subjects` が Policy の Subject と等しいか、その下にある Shared Memory を除きます（`starts_with(subject, policy || '.')`。`LIKE` は `_` が Wildcard のため使いません）。宣言が壊れた（配列でない、21 個以上、書式違反、文字列でない）Shared Memory は判定できないため除きます（Shared Memory の規則と同じ）。
  除いた行は順位にも影響しません。除いた行を無効にした DB と結果が全 Field で等しいことを、短い候補の上限で Test します（`test_retrieval_leakage.py`、`test_retrieval_eligibility.py`）。
- **Scope ごとの認可**（Decision 0019 の 1、2）: `user` は `memory.read`（`DENIED_ONLY`: 許可した読み取りは記録せず、拒否だけを 1 行。[Decision 0024](../../docs/decisions/0024-memory-read-capability.md)、Issue #115）、`shared` は `shared_memory.read`、`project` は DB から読み直した受諾済み Membership と `project.read`（Archived は読める。Pending deletion / Deleted / 招待中は読めず、尋ねもしない）、
  `repo` は `RepoAclSource` の ACL を `project.read` の Repository Resource で判定（`repo_ids` が明示的に空なら、Repository の Scope は飛ばし、Source を呼びません）、`project_group` は `ProjectGroupSource` の ID。Source の答えは 1 回だけ読んでコピーし、コピーできない・型や上限が違うものは `RetrievalSourceError` です。`Principal.project_roles` は信用しません。拒否は「その Scope が何も返さない」だけで、応答に出しません。
  決定を記録できない（`audit_unavailable`）ときだけ `RetrievalPermissionError` です。Retrieval が尋ねる Capability（`memory.read` / `shared_memory.read` / `project.read`）はすべて `DENIED_ONLY` のため、人間の許可した Retrieval は Audit の行を書かず、Audit の障害でも止まりません（拒否は記録します。`system` role の `user` Scope など）。`memory.use` は Retrieval では尋ねません（書き込み・提案に使い続けます）。Decision 0019 の 1 の `memory.use` を、Decision 0024 で `memory.read` に置き換えました（Issue #115 で実装）。
- **結果は読める Memory についてしか語りません。** 件数・合計・「他に n 件」は無く、Conflict Group・`duplicates`・Rerank の入力・順位・Score・`conflicts_incomplete` も、読める Memory だけから決まります。
- **Keyword**: PostgreSQL の全文検索（`simple`）。日本語は、Index 側で CJK の 1 文字ごとに空白を入れ、Query 側で隣り合う 2 文字の句を OR で並べます（形態素解析ではない近似。英語の機能語とひらがな 2 文字の組は Query から除く）。Index は Migration 0043 の `ix_memory_versions_search`（GIN、`status = 'active'` のみ）。
- **Vector**: Cosine 距離（`<=>`）。1 つの `embedding_model_id` だけを比べます。**ANN Index は作っていません**（Decision 0019 の 4）。`min_vector_similarity` の既定は `None`（Model が決まるまで下限を置かない）。
- **融合と Score**: RRF（`k = 60`）で順位だけを使い、0〜1 に正規化します。Reranker があれば `0.3 × 融合 + 0.7 × Score`。最終 Score は関連度に、Confirmation（1.0 / 0.85 / 0.7）、Stale（0.5）、Importance（0.8〜1.2）、Pin（1.1）、Scope の具体性（+2% ずつ）を掛けます。関連度 0 は 0 のままです。
- **鮮度**: `session_only` と、期限に達した `expiring` は返しません。`revalidate` の期限切れと `stale_since` は Stale Candidate（返して Score を下げる。`stale_policy = exclude` で候補の段階から除外）。`repo_commit` は呼び出し側が Head を渡したときだけ判定します。
- **重複と矛盾**: 近い Memory は、優先順位（Confirmed、Fresh、具体的な Scope、Score）が高い方に統合します。統合は、統合先が代表している Memory（すでに統合された複製を含む）の**どれとも** `conflicts_with` で結ばれていないときだけ行います。両端の複製を、第三の Memory が吸収して矛盾が消えることはありません（片方は別の Memory として残り、Conflict Group になる。乱数で作った複製と矛盾の Graph で、矛盾が Group から消えないことを Test します）。`conflicts_with` は**選ばず** Conflict Group として返し、Query に一致しない相手も（最大 20 件）取り込みます。Group は分けずに Top-N に入れ、入らなければ `dropped_conflict_groups` に数えます。
  `active` なのに読める `active` な後継を持つ Version は、候補にしません（上）。
- **System Policy**: Policy が覆う `shared` の Memory は返しません（[Decision 0009](../../docs/decisions/0009-shared-memory-administration.md)）。Shared を検索するときは、候補より前に Policy を読み、読めなければ失敗します（以前は Shared の候補があるときだけ読んでいました）。
- **部品の失敗**: `Embedder` / `Reranker` の失敗（例外・時間切れ・形の違う答え）は `RetrievalResult.degraded` で返し、残りの段階で答えます。答えの数値は、有限の `int` / `float`（`bool` は除く）だけを受け入れます。`10**400`（`float` に変換できず `OverflowError`）、`Decimal`、文字列、`nan`、`inf`、変換で例外を出す型も、Call を失敗させず無効な答えとして Degrade します（`stages.component_number`）。Query の Vector は長さ 1 に揃えてから送ります（pgvector は `float4` で、`1e39` は Database が拒否し、`1e30` の距離は `NaN` になるため。Cosine は向きだけを使うので順位は変わりません）。Source の失敗は `RetrievalSourceError`。全体は `timeout_seconds`（既定 10 秒）で切り（DB の接続を切ります）、部品は `stage_timeout_seconds`（既定 3 秒）です。
  Log には部品の名前と固定の例外名だけを出し、Query・Memory の本文・例外の Message は出しません。
- **入力の検証**: `RetrievalQuery` は生成時に検証し（Text の長さ・NUL・Surrogate、UUID は `uuid.UUID`、Enum は Member か正確な文字列、Collection の上限、コピー）、`HybridRetriever` は Constructor で全ての部品と数値を検証します。DB には触れる前に拒否します。

### Migration と権限

- Revision `0043` は **Index を 1 つ足すだけ**で Table は作りません（`grant_app_privileges` は不要）。`down_revision` は `0083`、鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087 → 0022 → 0083 → 0043`。
  Index の式は `memory/fulltext.py` の `search_document_sql()` の 1 か所で、Model・Migration・Query が同じ式を使います（Alembic は式を文字列で比べるため、PostgreSQL の表示に合わせて書いてあります。`test_retrieval_migration.py`）。`normalize(..., NFKC)` は UTF8 の Database が要ります。
- Retrieval が読む Table は `memory_versions`、`memory_embeddings`、`memory_relations`、`projects`、`project_members` の 5 つで、**SELECT だけ**です（0026 と 0040 の権限で足ります）。`test_retrieval_grants.py` は、Test を Application の Role と「この 5 つの SELECT だけを持つ Role」で実行し、5 つの SELECT を 1 つずつ外すと失敗することを確かめます。
  Retrieval が何も書かないこと、Application の Role が Index を DROP / 変更できないことも確認します。

### 制限と未確認の点

- 日本語の Keyword は近似です。無関係な語の一致も拾います。Keyword で検索できるのは `title` と `content` の先頭 100,000 文字までです（tsvector は 1 MB を超えられず、超える Memory の INSERT が Index で失敗するため。Shared Memory の上限は 20,000 文字。`fulltext.SEARCH_TEXT_CHARS`）。Vector の Embedding Model は未定で、Fake は意味を理解しません（Recall / MRR は Benchmark の課題）。
- Membership の読み取りから Memory の読み取りまでの間に Membership が外れても、その 1 回は読めます。応答の時間から Memory の存在を推測できないことは保証しません（保証は応答の内容）。
- Agent（`AgentGrant`）経由の Retrieval、HTTP の Endpoint、ANN Index、Repository / Project Group の実体（PAW-027 と Group の定義）は含みません。
- 上限は**候補**にかかります。Top-N（`limit`）は、その後の重複の統合と Conflict Group の単位で決まるため、候補が上限より多くても、統合の結果 `limit` に満たないことはあります（除外された行のせいではありません）。
- `revalidate_after` を月・年の単位で保存すると、SQL（暦の月）と Driver の `timedelta`（30 日 / 365 日）で境界がずれ得ます。要件の例は日数（`90d`）で、Test はその形です。
- 鮮度（`expiring` の期限、`revalidate` の期限）は、注入した Clock（既定は Process の時計）で 1 回だけ判定します。権限の判定ではないため、Queue や Redeemer のように Database の時計は使いません。
- 実 PostgreSQL 18 でだけ Test しました。`REPEATABLE READ` を Retrieval の 1 Transaction に使います。Retrieval は Membership の読み取りと候補の読み取りで、接続を 2 回開きます（`Database.run_abortable`）。

### Test

`tests/test_retrieval_*.py`、`retrieval_support.py`、`retrieval_pg_support.py` です。標準 `unittest` だけです。
`test_retrieval_text.py`、`test_retrieval_ranking.py`、`test_retrieval_grouping.py`（乱数の複製と矛盾の Graph に対する Oracle を含む）、`test_retrieval_component_output.py`（部品が返す悪意のある数値）、`test_retrieval_query_validation.py`、`test_retrieval_fakes.py`、`test_retrieval_service_validation.py` は DB を使いません（表駆動の入力検証を含む）。残りは実 PostgreSQL（`PAW_TEST_DATABASE_URL`）で、未設定なら Skip します。
`test_retrieval_eligibility.py` は、返さない行が候補の上限を使わないことを、候補の上限より多い「返さない上位の行」を足して**結果が変わらない**ことで確かめます（Policy に覆われた Shared Memory、Stale、後継のある行を、Keyword と Vector と Rerank の各上限で）。続けて、SQL の条件が元の規則と同じであることを、行ごとに突き合わせます（Stale は `freshness_of`、Policy は Shared Memory の `_subjects_of` と `overriding_policy_ids`。乱数と境界の例、夏時間のある Session の時刻を含む）。`test_retrieval_service_concurrency.py` は 1 つの `HybridRetriever` への同時呼び出しで Caller の結果が混ざらないこと、Cancel が伝わり後続の呼び出しが使えることを確かめます。
**Permission Leakage 0**（`test_retrieval_leakage.py`）: 明示した攻撃（Vector が他人の Memory とぴったり一致する Query、読めない Memory との Conflict・重複・後継、Reranker への入力、読めない Project の指定、拡張して公開された Memory の旧版など）と、
乱数で作った世界（User・Project の全状態・Membership・Repository の Override・Group・全 Scope と Status・鮮度・Relation。`random.Random(seed)`）で、Caller ごとに (1) 独立に書いた Oracle が読めるとする集合に、Hit・Conflict Group・`duplicates` が収まること、(2) 読めない Memory を無効にした DB の結果と**全 Field が等しい**こと、(3) Reranker が読めない Memory の本文を見ないことを確かめます。
`benchmarks/retrieval_metrics.py` の Permission Leakage（Top-K のうち許可されていない ID の数）と同じ考えを、Backend の Test として実装しています（Backend は `benchmarks` を import しません）。
実装の SQL を変えて Test が失敗することも確認しました（Vector / Keyword の権限条件を外す、Relation の片端・相手の取得の条件を外す、`scope IN` を外す、招待・Pending deletion を含める、Status・期限・`session_only` の条件を外す、Resolver の判定を外す、など）。

## Memory Versioning / Freshness

[PAW-042](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/36)（Revision `0042`、`paw_backend/memory/versioning/`）で実装しました。
要件は [REQUIREMENTS.md](../../REQUIREMENTS.md) の「Memory Conflict / Versioning / Retrieval」「Memory Freshness / Revalidate Policy」「Manual Memory Editing / Concurrency」と
[Memory Architecture](../../docs/MEMORY_ARCHITECTURE.md) の 10・11・15・17 節です。要件が決めていない選択（Relation ごとの意味、誰がどの Scope を変えられるか、手動で書ける鮮度、Stale Candidate・期限・Session 終了の処理）は
[Decision 0034](../../docs/decisions/0034-memory-versioning-freshness.md)（**Approved、2026-09-28。Human が全点を推奨どおりに承認**）の推奨どおりに実装しました。
編集と復元の HTTP の Endpoint は Issue #186 で足しました（[Memory の HTTP API](#memory-の-http-apiissue-186decision-0068approved)）。廃止・Revalidate・Relation の Endpoint はまだありません。定期 Job と Task の終了の配線は Issue #125（Decision 0047）です。

### Version（`MemoryVersioningService`）

どの変更も**新しい Version**で、古い Version は履歴に残ります（物理的な上書き・削除はしません）。現在の Version は `version_number` が最大のものです。

**本文の長さ（Issue #147、Decision 0053）**: `memory_versions.content` は 1〜20,000 文字です。Service は長すぎる本文を `MemoryInputError`（`content`、`TOO_LONG`）で先に拒否し、Migration `0147` が同じ上限を CHECK 制約 `ck_memory_versions_content_length` にします（Application の Role にも効き、Role は制約を外せません。値は `memory.models.MAX_VERSION_CONTENT_CHARS`、`memory.versioning.limits` と `memory.shared.limits` の `MAX_CONTENT_CHARS` と食い違えば Test が失敗します）。上限を超える行が既にあれば、Migration は件数・先頭 5 件の Version の ID・一覧の SQL（`SELECT id, memory_id, status, char_length(content) FROM memory_versions WHERE char_length(content) > 20000 ORDER BY memory_id, id`）を示して止まり、Schema もデータも変えません（切り詰めない）。行を人が片付けてから、もう一度 `alembic upgrade head` を実行します。

| 操作 | 現在の Version `n` | 新しい Version | Relation（新 → 旧） |
| --- | --- | --- | --- |
| `create_memory` | — | `1`、`active`、`confirmed`、Actor は本人 | — |
| `edit_memory` | `active` → `superseded` | `n + 1`、`active`、`confirmed`、変えなかった項目と Pin は引き継ぐ | `supersedes`（理由は変えた項目名）。`n` が `observed` / `inferred` なら `confirmed_from` も |
| `restore_version` | `active` → `superseded`（`deprecated` はそのまま） | 選んだ過去の Version の内容で `n + 1` | `supersedes`（理由 `restore`） |
| `deprecate_memory` | `active` → `deprecated` | 書かない | — |
| `revalidate_memory` | `active` → `superseded` | 同じ内容で `n + 1`、`verified_at` は今、Stale の印なし | `supersedes` と `revalidated_from` |
| `relate_memories` | — | 書かない | 2 つの Memory の現在の Version の間に `supersedes`（古い方を `superseded`。同じ公開範囲だけ）、`extends`、`conflicts_with`（両方 `active` のまま） |

- **Optimistic Lock。** 変更はどれも `expected_version`（手動の Relation は両方の Memory の分）を取り、現在の番号と違えば `MemoryVersionConflictError`（何も書かない）。Memory ごとの Advisory Lock と現在の Version の `FOR UPDATE` で、この Service どうしは直列になります。Lock を取らない Journal の Consolidator とは、`UPDATE ... WHERE status = 'active'` の行数と `(memory_id, version_number)` の Unique で、後から来た方が失敗します（Lost Update にならない）。Consolidator が Version `n` を Lock したまま `n + 1` を Commit した場合は、`FOR UPDATE` の後に最大の番号を新しい Statement で読み直し、新しい Version を Lock し直すので、`NOT_ACTIVE` ではなく現在の番号を示す `MemoryVersionConflictError` になります（`tests/test_memory_versioning_races.py`）。
- **履歴。** Status の変更は Database の Trigger が `memory_metadata_changes` に本人を Actor として記録します（Revision `0071`。`metadata_change_actor` を同じ Transaction で先に実行）。`history` は全 Version を古い順に返します（History Graph の Node）。
- **出典を写す（[Decision 0045](../../docs/decisions/0045-memory-edit-sources.md)、Approved）。** `edit_memory` と `revalidate_memory` は `n` の、`restore_version` は復元した Version の `memory_sources` を新しい Version にすべて写し（`created_at` もそのまま。Database の中の `INSERT ... SELECT` で、値は Backend に届かない）、書いた人の `user_confirmation`（`source_ref = "memory_confirmed_by:<user id>"`）を 1 行足します（写した中に同じ行があれば足さない）。削除済みの会話を指す（何も指さない）`conversation` の出典は写しません（Database が新しい行として拒否するため）。会話・Task の削除でその Version をどう処理するかは、会話の削除の Issue で決めます。
- **由来する Version の検索（`MemoryDerivation`）。** `versions_from_conversation(conversation_id)` / `versions_from_task(task_id)` は、その会話（Message の出典を含む）・Task（`source_type = task`、`source_ref = str(task_id)`）を出典に持つ Version と、そこから人が編集・復元・Revalidate で書いた Version（`attributes` の `edited_from_version` / `restored_from_version` / `revalidated_from_version`、`actor_type = 'user'` だけ）を推移的に、状態・Scope を問わず返します（ID・番号・出典を直接持つか。内容は返さない）。写しのない既存の Version も辿りで見つかるので Backfill の Migration はありません。会話の削除の Flow が `system` として呼ぶ Backend 内部の検索です（認可はない）。
- **Retrieval は `active` だけ。** 編集・復元・廃止・Relation の後の Retrieval（PAW-043）は、新しい `active` の Version だけを返します（`test_memory_versioning_service.py` が Retrieval で確かめます）。
- **Scope は狭めるだけ。** `edit_memory(..., MemoryChanges(scope=MemoryScope.USER))` は `project` の Memory を編集者本人の `user` の Memory にします（REQUIREMENTS.md「Scope変更」: 即反映）。`user` の `n + 1` を書くのと `project` の `n` を `superseded` にするのは同じ Transaction です。要る権限は `project.memory.use`（Contributor 以上）と自分の `memory.use`（Decision 0034 の 3 と 12。12 は案 A で承認）。以後メンバーには履歴も Not Found で、`project` の Version からの復元は `SCOPE_MISMATCH` です。
- **変えられないもの。** Scope を広げること（確認の Flow、PAW-044。`InvalidMemoryInputError` の `scope` / `not_allowed`）。`session_only` と `repo_commit`（Repo Memory だけ）の鮮度は手動で書けません。`expiring` は今より後、`revalidate` の間隔は 1 時間〜10 年、Trigger は閉じた語彙（`related_setting_changed`、`member_changed`、`model_changed`、`external_service_changed`、`phase_changed`）。
- **分類の意味。** `rules.plan_relation` は LLM の分類（`same` / `extends` / `supersedes` / `conflicts` / `unrelated`）を、書くか・どの Relation か・古い方を退役させるか・人の確認が要るかに対応させます。退役させるのは `supersedes` だけで、`conflicts` は人の確認を要します。

### 誰が変えられるか

呼べるのは人間の `Principal` だけです（Agent と `system` は Journal 経由で候補を書く）。Authorizer はどの判断も Audit に記録します。

| Scope | Capability | 備考 |
| --- | --- | --- |
| `user` | `memory.use`（Owner 本人） | Owner / Admin でも他人の Private Memory は変えられない |
| `project` | `project.memory.use`（Contributor 以上）。履歴の閲覧は `project.read` | Role と Project の状態は Database から読む（呼び出し側の Role は信じない）。Archived の Project は拒否。書き込みは先に `projects` の行を `FOR SHARE` で Lock してから状態と Role を読むので、`ProjectService` の Archive・メンバーの削除・Role の変更（その行を `FOR UPDATE` で Lock する）と直列になる（`tests/test_memory_versioning_races.py`） |
| `shared` | — | `MemoryScopeNotSupportedError`（`SharedMemoryService` が扱う） |
| `repo`、`project_group` | — | まだ扱わない（Decision 0034 の 3）。Not Found |

他人の Memory・メンバーでない Project の Memory への拒否は、存在しない ID と同じ `MemoryNotFoundError` です（存在を教えない）。エラーの文言は閉じた語彙だけで、本文・ID・Driver の文言を含みません。Database のエラーはそのまま外に出しません（SQLAlchemy の文言は Bind Parameter を、PostgreSQL の `DETAIL` は行を含みうる）。Lock の Timeout は `MemoryBusyError`、他の Writer との競合は `MemoryVersionConflictError` / `MemoryStateError`（`already_related`）、それ以外は `MemoryDatabaseError`（`sqlstate` だけを持つ）にし、`__cause__` / `__context__` から元のエラーを外します。鮮度の Job も同じです（`tests/test_memory_versioning_errors.py`）。

**ACL は SQL で掛けます**（`memory/acl.py` の不変条件）。Version の内容（題・本文・属性など）を読む Query はどれも、Authorizer が許した公開範囲から作った `readable_memory_versions` と `scope IN` を WHERE に含みます。読めない Version（広げる前の Private な Version など）は Backend に届かず、後から捨てるのではありません。例外は 2 つだけで、どちらも ACL の入力しか返しません: 認可の前に読む**公開範囲の列**（`scope` と 4 つの Scope ID、現在の Version の ID と番号。ACL はこの列から決まり、拒否の Audit と Not Found のために要る）と、手動の `supersedes` / `extends` の**循環検査**（Graph 全体を辿り、真偽を 1 つ返す）。鮮度の Job は `system` の Actor で UPDATE して件数を返すだけで、内容を読みません。`test_memory_versioning_service.py` は、実行された SELECT を取り出して再実行し、返った値に Private な題・本文がないことを確かめます。

### 鮮度の Job（`FreshnessMaintenance`）

Backend 内部の Job です（認可はなく、変更は `system` を Actor として記録されます）。Application は `mark_revalidation_due` と `expire_due` を周期で、`end_task` を Task の終了で呼びます（Issue #125、Decision 0047。「DAG Agent Orchestrator」の「本番の組み立て」）。1 回の呼び出しで最大 `batch`（既定 500）件を、ロックした CTE（`FOR UPDATE SKIP LOCKED`）で選んで変え、変えた件数を返します。0 になるまで繰り返します。同じ Version に 2 回印を付けません。

| Method | 対象 | 何をするか |
| --- | --- | --- |
| `mark_revalidation_due` | `revalidate` で `verified_at + revalidate_after` を過ぎた（UTC） | `stale_since` を付ける（`active` のまま。Retrieval は Stale の印つき・低い Score で返す） |
| `mark_triggered(trigger, target)` | その Trigger を待つ `revalidate`。対象は User / Project / Repo / Workspace 全体 | 同上 |
| `mark_repo_head(repo_id, commit_sha, branch=)` | その Repository の `repo_commit` で commit が Head と違う（別の Branch の Memory は除く） | 同上 |
| `expire_due` | `expiring` で `expires_at` を過ぎた | `deprecated` |
| `end_session(conversation_id)` | その Conversation を Source に持つ `session_only` | `deprecated`（消さない） |
| `end_task(task_id)` | その Task を Source に持つ `session_only`（`source_type = task`、`source_ref = str(task_id)`） | `deprecated`（消さない） |

Stale Candidate への答えは、まだ正しければ `revalidate_memory`、変わったなら `edit_memory`、もう正しくなければ `deprecate_memory` です。

### Database と権限

Migration `0042` の `down_revision` は `0124` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087 → 0022 → 0083 → 0043 → 0030 → 0027 → 0071 → 0086 → 0088 → 0023 → 0041 → 0034 → 0108 → 0124 → 0042`）。Revision ID は Issue 番号で、鎖の順序ではありません。統合時に Orchestrator が並びを確認します。
Index を 1 つ足すだけです: `ix_memory_versions_freshness_due`（`memory_versions (freshness_policy) WHERE status = 'active' AND freshness_policy <> 'permanent'`）。Job が履歴全体を読まないためで、Table・列・制約・Trigger・権限は変えません。
Service と Job は、Revision `0026` / `0040` / `0071` が与えた権限（`memories` / `memory_versions` / `memory_relations` の INSERT、`memory_versions` の `status` と `stale_since` の UPDATE、Trigger の `memory_metadata_changes` の INSERT、`projects` / `project_members` の SELECT、`projects` の行の `FOR SHARE`（Revision `0026` の `projects` の列の UPDATE の権限で足りる）、出典の写しと由来の検索のための `memory_sources` の SELECT と INSERT（Revision `0040`））だけを使います。

### Test

`apps/backend/tests/test_memory_versioning_*.py`、`test_memory_freshness*.py`、`test_memory_edit_sources.py`（出典の写しと由来の検索）、`versioning_support.py` です。`test_memory_versioning_rules.py` は DB を使いません。
それ以外は実 PostgreSQL（`PAW_TEST_DATABASE_URL`）を使い、未設定なら Skip します。時刻は注入した Clock です。
`test_memory_versioning_grants.py` は Service と Job の Test を非 Superuser の Application の Role で実行し、その Role が Version の本文や `verified_at` を書き換えられず、履歴を消せず、Index を落とせないことを確かめます。

## Memory の HTTP API（Issue #186、Decision 0068、Approved）

[Issue #186](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/186) で実装しました（`paw_backend/memory/board/`、`api/v1/memory.py`）。Web の Memory 画面（PAW-063）の `MemorySource` の接続先です（`apps/web/src/memory/apiSource.ts`）。
要件と既存の Decision が決めていない選択（読み取りの置き場所、件数と一覧の意味、一覧の上限、検索、履歴に出す範囲、`can_write`、変更者の名前）は [Decision 0068](../../docs/decisions/0068-memory-http-api.md)（**Approved**）の推奨どおりに実装しました。Migration はありません。

| Method / Path（`/api/v1/memory` 以下） | 内容 |
| --- | --- |
| `GET /scopes` | 読める Scope の木と、各 Scope の Memory の件数（User、Project › Project 共通・Repository、Shared） |
| `GET /memories?scope=…[&project_id][&repo_id][&q]` | その Scope の各 Memory の今の版（ピン留め・新しい順に最大 500 件、超えたら `truncated`）。`q` は題・本文・出典の `source_ref` の部分一致 |
| `GET /memories/{id}/history` | 読める版（古い順）、両端が読める関係、関係の先の読める版、`can_write` |
| `GET /memories/{id}/versions/{n}/sources` | その版の `memory_sources` |
| `POST /memories/{id}/edit` | `MemoryVersioningService.edit_memory`（`expected_version`、`title` / `content` / `reason`） |
| `POST /memories/{id}/restore` | `MemoryVersioningService.restore_version`（`expected_version`、`source_version`、`reason`） |

- **読める範囲**は Hybrid Retrieval と同じ決め方です（`user` は本人の Memory への `memory.read`、`project` / `repo` は Database から読んだ Membership・Project の状態・Repository の ACL で `project.read`、`shared` は `shared_memory.read`）。どれも `DENIED_ONLY` なので、許可した読み取りは Audit を書きません。SQL はどの読み取りにも `readable_memory_versions` を入れます。
- Memory の Scope は今の版の Scope です。一覧と件数は今の版の状態を問いません（画面の Filter が分ける）。Shared は今の版が `active` のものだけです（削除済みは管理者が `SharedMemoryService` で見る）。
- 履歴の版は、読める版で、かつその Memory の今の版が読めるものだけです（広げる前の Private な版はその公開範囲を読める人だけ、狭めた Memory は Project のメンバーに全版が見えなくなる）。関係は両端が読めるものだけで、読めない辺は Backend にも届きません。
- 1 回の読み取りは `REPEATABLE READ, READ ONLY` の 1 つの Snapshot です。権限の材料（Membership・Project の状態・ACL）と Memory の行が同じ時点の値なので、権限を読んだ後に外された Membership や足された Memory は見えません。
- `can_write` は表示のための答えで、Audit を書かない、注入された `Authorizer` の Policy での判定（`authz.policy.decide`）です。最終の判定は書き込みのとき `MemoryVersioningService` が行い、Audit に残します。Repo と Shared の Memory はこの API では読むだけです。
- `actor_name` は人が書いた版の Login 名です（削除済みの User、Agent、System は `null`）。
- 読めない Memory・Scope は、存在しないものと同じ 404 `memory_not_found` です。衝突は 409 `memory_version_conflict`（何も書かない）、状態の誤りは 409 `memory_state_conflict`、Viewer の編集は 403 `forbidden` です。編集と復元に Step-up は要りません（CSRF は Origin の検査）。
- 手動の `supersedes` の取り消し（Decision 0065）は作っていません（Decision 0068 の 12。Domain の変更が要るため別の Issue）。

Test は `tests/test_memory_board.py`（読み取りモデル。見えてはいけないもの: 他人の Private Memory、メンバーでない Project、`read` を外した Repository、広げる前の版、読めない辺、削除済みの Shared）、`tests/test_memory_http.py`（Session つきの HTTP。401、応答の形、404・409・422・403、Cross-origin の拒否、Audit）、`test_memory_versioning_grants.py`（読み取りモデルの Test を Application の Role で実行）です。

## Inferred Preference の確認 Flow（Issue #38、PAW-044、Decision 0081）

[Issue #38](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/38) で実装しました（`paw_backend/memory/preferences/`、`api/v1/memory_preferences.py`、Migration `0192`）。`Observation → Candidate → Confirmation → Confirmed`（REQUIREMENTS.md「Inferred Preference / Confirmation Flow」）の Backend と API です。UI は承認済みの Design board がないので、まだありません。
要件と既存の Decision が決めていない選択は [Decision 0081](../../docs/decisions/0081-inferred-preference-confirmation-flow.md)の推奨どおりに実装しました。

| Method / Path（`/api/v1/memory/preferences` 以下） | 内容 |
| --- | --- |
| `GET /candidates` | 本人の候補（未確認の Private な Memory と、Journal が保留した候補）と根拠（`frequency`・Project / Repository の数・言葉の強さ・一貫性・Risk）、推奨 Scope、ボタン、`ready`（いま聞くか） |
| `POST /memories/{id}/confirm` | `expected_version` と、ボタン（`scope` = `repo` / `project` / `user` と ID）か `その他...` の構造（`preference`）、`acknowledge_high_risk` → confirmed の新しい Version |
| `POST /memories/{id}/reject` | 保存しない（`rejected` + `deprecated` の新しい Version） |
| `POST /memories/{id}/interpret` | 自由入力の構造化プレビュー（何も書かない） |
| `POST /held/{entry_id}/{item_index}/confirm` / `reject` / `interpret` | 保留された候補（key ごとの最新の未回答の項目）への同じ操作 |

- **観測**は Journal の Consolidated な Entry の `outcome` の項目です（新しく保存しない）。根拠は本人の行からその場で計算します。言葉の強さのために本人の Message を読みますが、返しません。
- **推奨 Scope**: 同じ Repository だけ → Repo、同じ Project の中 → Project、複数の Project か Project の外 → User。`ready` は 3 回の観測か「今後」「基本的に」等の発言 1 回（全部「今回」なら聞かない。矛盾していても聞かない）。
- **確認**は `MemoryVersioningService` と同じ Lock・認可・履歴の規則で書きます（`PreferenceConfirmationService` はその Subclass）。同じ Memory の `n + 1` を `confirmed` で選んだ Scope に書き、`supersedes` と `confirmed_from` を張り、出典を写して本人の `user_confirmation` を足します。Project / Repository に広げるにはそこでの `project.memory.use`（Repository は保存された ACL つき）が要ります。広げる前の Private な版は Private のままです。
- **保留された候補**（`held_high_risk` / `held_confirmed` / `held_widened`）の確認は key の Memory の次の Version か新しい登録済みの Memory を書き、答えを `memory_preference_resolutions` に残します。保存しないも答えとして残り、同じ key の新しい保留が来たら新しい質問になります。
- **高リスク**（Merge・削除・公開・ACL / 権限・Credential・外部送信、または「必須」の規則）は `acknowledge_high_risk: true` がなければ 409 `preference_high_risk_unacknowledged` で何も書きません。確定しても Memory だけで（`attributes.preference.policy_effect = "none"`）、権限・ACL・Merge Policy は何も変わりません。
- **自由入力**は、`app.state.preference_interpreter`（`PreferenceInterpreter` の Port。`preference-interpretation-v1` の JSON を返すモデル）があればそれが、なければ・失敗したら規則の Interpreter が構造にします（`interpreted_by`）。モデルは ID を名指せず、Risk は Backend の判定より下げられません。`project_group` は本人の Memory に条件（`適用対象: …`）を書いて保存します。本番の配線（Issue #208、Decision 0083 の 1）: `create_app(compute=..., local_model=LocalModelSetup(base_url=...))` のとき、Local の Main Model（vLLM の OpenAI 互換 API）に Tool なしの 1 回の Request で聞く `agents.ModelPreferenceInterpreter` を、`compute.ScheduledInterpreter`（Scheduler の Main Model の `INTERACTIVE` の Lease の中でだけ呼ぶ。取れない・`revoked` になったら `InterpreterUnavailableError` ですぐに規則の Interpreter）で包んで置きます。Task に属さないので、Task の Budget と `local_usage` には入りません。`local_model` がなければ今までどおり規則の Interpreter だけです（環境変数の設定はなく、`ComputeSetup` と同じく配備が渡します）。
- 誤り: 候補が答えられた・変わった 409 `preference_candidate_changed`、版の衝突 409 `memory_version_conflict`、書けない Scope 403 `forbidden`、広げた Memory を別の Project に移す 422 `validation_error`。入口は Memory 画面と同じ `memory.read`（本人の Memory）です。

Test は `tests/test_preference_rules.py`・`test_preference_interpretation.py`（純粋な規則と構造）、`test_preference_service.py`（PostgreSQL。候補と根拠、確認・保存しない、権限、高リスク、自由入力）、`test_preference_flow.py`（Journal と Consolidator を通した end-to-end）、`test_preference_http.py`、`test_preference_grants.py`（Application の Role で実行）、`test_preference_migration.py` です。

## Memory Markdown Projection

[PAW-045](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/39)（`paw_backend/memory/projection/`、`paw_backend/cli/memory_projection.py`、`deploy/systemd/paw-memory-projection*`）で実装しました。**Migration はありません。**
要件は [REQUIREMENTS.md](../../REQUIREMENTS.md) の「Storage / Markdown Projection」「Memory Markdown Backup / Backup Authority」「Storage placement: HDD Model Store / Memory Markdown」と [Memory Architecture](../../docs/MEMORY_ARCHITECTURE.md) の 1・2・4〜7・19 節です。
要件が決めていない選択（出力先と拒否する場所、配置、投影する Version、形式、Secret、権限、実行と失敗の通知）は [Decision 0038](../../docs/decisions/0038-memory-markdown-projection.md)（**Approved、2026-09-28**）の推奨どおりに実装し、人間が推奨どおりに承認しました。Timer の有効化は、運用者が出力先と環境 File を用意してから行います（Decision 0038 の「承認後の扱い」）。

PostgreSQL が正本で、Markdown は人が読むための常時生成ビューです（Backup・Recovery の Fallback。Git への commit / push は PAW-047）。Chat の経路からは呼びません。

```text
$PAW_MEMORY_PROJECTION_DIR/                 # 0700。Backend の OS User だけが読める
├── .paw-memory-projection                 # Marker: この Directory は Projection のもの
├── users/<user-id>/<memory-id>.md, INDEX.md
├── projects/<project-id>/...
├── project-groups/<project-group-id>/...
├── repos/<repo-id>/...
└── shared/...                              # File はすべて 0600
```

### 何を、どう書くか

- 各 Memory の**現在の Version**（`version_number` が最大）を、その公開範囲の Directory に 1 File（`<memory-id>.md`）で書きます。Status は問わず Front Matter と `INDEX.md` に示し、`session_only` は書きません。過去の Version・Relation・Provenance は書きません（PAW-047）。
- 1 回の実行は `REPEATABLE READ, READ ONLY` の 1 つの Snapshot から作ります。公開範囲を狭めた Memory（`project → user`）は、`projects/` から消えて `users/<編集者>/` に現れます。
- **diff-friendly**: Front Matter の Key の順は固定で値は JSON、改行は LF、時刻は UTC、実行の時刻は書きません。変わらない File は書き直さない（更新時刻も変えない）ので、Git の差分は変わった Memory だけです。Directory と File の名前は ID だけで、Memory の文字列は Path を選べません。
- **Secret**: Title・本文・Branch 名・Memory の種類（`memory_type`。`[a-z][a-z0-9_]{0,63}` の自由記述で、小文字の Token も通るため）の、認識できる Credential（`tools.credentials.redact_text`）を `[REDACTED]` にしてから書き、件数を Front Matter と Audit に残します。PostgreSQL の本文は変えません。

### 書き先の安全（`writer.py`）

- 出力先は絶対・正規の Path で、**git の Work Tree の中ではなく**（git が Repository とみなす `.git` がその Directory にも上にもない）、**Home の中でも上でもない**（`/home` と `uid >= PAW_REPOSITORY_MIN_LINUX_UID` の Account の Home）こと。既存なら自分の所有で、空か Marker を持つこと。満たさなければ何も書かずに失敗します（`check_target:<理由>`）。拒否した Directory の権限も変えません（`0700` にするのは受け入れた後）。
- 書く前の確認（`sync` の最初）で、Root と Projection が開くすべての Directory（上の Directory・`<uuid>` の Directory）に git が Repository とみなす `.git` があれば、何も書かず消さずに失敗します（`write_files:inside_git_work_tree`）。受け入れた後に中へ作られた Checkout へも書きません。
- Directory は `0700`、File は `0600`（`fchmod`、umask によらない）。Directory は親の `dir_fd` から `O_NOFOLLOW` で開き、Symbolic Link があれば失敗します（`unsafe_entry`）。File は一時名に書いて `fsync` し `rename` するので、Link・Hard Link の先へは書きません。
- Projection が作れる名前（`<uuid>.md`、`INDEX.md`、上の Directory、`<uuid>` の Directory、自分の一時 File）以外は読まず消さず、`unmanaged` として数えるだけです。
- Marker の `flock`（非 Blocking）を読み取りの前から結果を Audit に記録し終えるまで持つので、同時の 2 つ目の実行は何もせず（初回の 2 つの実行が同時でも、Marker は一時名に書いて fsync した後に hard link で置くので、後の実行は先の Marker を置き換えずに確かめて同じ File の Lock を待たずに失敗します）、Lock を取った PAW-047 は目の前の File に対応する結果を必ず読めます。SIGTERM が記録の最中に来ても、記録を終えてから取り消しになります（すべての Step が成功した後の SIGTERM は、Flag を残して 2 行目の `write_files:CancelledError` を記録します）。

### 実行と失敗の通知

```bash
# /etc/paw/memory-projection.env に PAW_DATABASE_URL と PAW_MEMORY_PROJECTION_DIR を置く
python -m paw_backend.cli memory-projection-run                 # 1 回の投影
python -m paw_backend.cli memory-projection-check --max-age-minutes 30   # 監視（読み取りだけ）
```

- 接続は `PAW_DATABASE_URL`（Application の Role）。`memory_versions` の SELECT と `audit_events` の INSERT / SELECT（Revision `0040` / `0025` / `0086` の権限）だけを使います。
- 実行ごとに `audit_events` へ 1 行（別の Transaction）: `memory.projection.completed`（`reason = memories=N written=N removed=N redacted=N`、長すぎて検査できない本文を切ったときは続けて ` truncated=N`）か `memory.projection.failed`（`reason = <step>:<code>`。Path・例外の Message・Memory の文字列は書かない）。`resource_kind = memory_projection_run`。
- `memory-projection-check` は、最後の成功が何分前かを Database の時計で測ります（その行の `recorded_at` と、読んだときの `now()`）。Host の時計がずれていても、古い Projection を新しいと見たり、新しいものを古いと見たりしません。
- 終了コードは `0` 成功、`1` 拒否（同時実行など）、`2` 環境（設定・DB）、`3` 投影の失敗。`run` で DB に届かない（読み取りも失敗の記録も失敗した）ときも `2` です。0 以外で `paw-memory-projection-failure.service`（`OnFailure=`）が `crit` の Journal と `wall` を出します。読み取りの失敗は既存の File を消しません。書き込みの途中の失敗では、File ごとには原子的ですが、Directory によって新旧の Snapshot が混ざることがあり、次に成功した実行が直します。書く前に Tree 全体を確かめるので、`unsafe_entry` の実行は何も変えません。書く前に Root へ `.paw-memory-projection-incomplete` を置き、`completed` を記録できた後にだけ消すので、途中で失敗した実行や結果を記録できなかった実行の後は Flag が残ります。Flag を消せなかった実行は失敗です（2 行目の `write_files:<code>`、終了コード 3）（PAW-047 は Marker の Lock を取り、Flag がなく最後の実行が成功したときだけ写す。Decision 0038 の 9）。
- `deploy/systemd/paw-memory-projection.timer` は 5 分ごと（`OnCalendar=*:0/5`、`Persistent=true`）。Service は Backend と同じ OS User で、`ProtectHome=true`・`ProtectSystem=strict`・`ReadWritePaths=/srv/personal-ai/memory`・`UMask=0077` です。`projection_status` は最後の実行と最後の成功を返します（Backup / Recovery の画面の「Last successful projection generation」に使える）。「最後」は Database の時計の `recorded_at` の順で、Host の時計が戻っても、新しい失敗が古い成功の陰に隠れません。

### 制限と未確認の点

- Memory の保存ごとの即時の再生成（Event 駆動）と、画面からの手動実行はまだありません（最大 5 分の遅れ。Memory UI / PAW-047）。
- 投影は毎回全 Memory を読みます。件数が大きくなれば差分の読み取りが要ります。
- User ごとの Linux の Owner（`chown`）には分けません。Directory は Server の運用者・Backup・Recovery のためのもので、User は Memory UI（後続）で読みます。
- Secret の検出は最善の努力です（検出できない形は File に入り得る）。

### Test

`apps/backend/tests/test_memory_projection_*.py` と `projection_support.py` です。`test_memory_projection_render.py`・`_writer.py`・`_runner.py` は DB を使わず、`tempfile` の Directory にだけ書きます。
`test_memory_projection_postgres.py`・`_cli.py`・`_grants.py` は実 PostgreSQL（`PAW_TEST_DATABASE_URL`）を使い、未設定なら Skip します。`_grants.py` は非 Superuser の Application の Role で同じ Test を実行し、その Role が Memory の本文や Audit の行を書き換えられないことを確かめます。

## Recovery Repository（Backup / Restore）

[PAW-047](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/41)（`paw_backend/recovery/`、`paw_backend/cli/recovery.py`、`deploy/systemd/paw-recovery-backup*`）で実装しました。**Migration はありません。**
要件は [REQUIREMENTS.md](../../REQUIREMENTS.md) の「Memory Markdown Backup / Backup Authority」「Dedicated Recovery Repository」「User Deletion Retention」です。
要件が決めていない選択（Checkout の置き場所と安全の条件、形式、入れないもの、削除中の User、Restore の範囲・上書き・誰が実行するか、Restore の元の検証、戻さないもの）は [Decision 0054](../../docs/decisions/0054-recovery-repository-projection-restore.md)（**Approved**）の推奨どおりに実装しました。Timer の有効化は、運用者が Private Repository・Deploy Key・Checkout・環境 File を用意し、Unit File を配備してから行います（Decision 0054 の「承認後の扱い」）。

PostgreSQL が Operational Source of Truth で、Recovery Repository（専用の Private Repository）は Disaster Recovery Source です。通常時は Git から DB へ同期しません。

```text
$PAW_RECOVERY_REPOSITORY_DIR/            # 専用の Private Repository の Clone。0700
├── .paw-recovery-repository            # Marker（Commit される）
├── manifest.json                       # recovery_format_version: 1、workspace_schema_version（Alembic の Head）、counts、checksums_sha256
├── recovery/checksums.sha256           # 他の全 File の sha256（sha256sum -c で読める）
├── memory/                             # Memory Markdown Projection の写し（人が読む）
├── users/<id>.json                     # User（Credential なし）と Quota
├── deletions/users/<id>.json           # 削除中の User: id と status だけ
├── projects/<id>.json                  # Project と Member（ACL）
├── repos/<id>.json                     # Repository・Remote・acl_allowed
├── memory-records/<id>.json            # 全 Version（本文）・Relation・Source（Restore はここから戻す）
├── policies/auth-policy.json, policies/shared-connections.json
└── tasks/<id>.json                     # Task の Recovery Summary（戻さない）
```

### Backup（`recovery-backup-run`、30 分ごと）

```bash
# /etc/paw/recovery-backup.env に PAW_DATABASE_URL・PAW_MEMORY_PROJECTION_DIR・PAW_RECOVERY_REPOSITORY_DIR を置く
python -m paw_backend.cli recovery-backup-run                          # 1 回の Backup（手動の Backup も同じ）
python -m paw_backend.cli recovery-backup-check --max-age-minutes 90   # 監視（読み取りだけ。経過時間は DB の時計で測る）
```

- Checkout は絶対・正規の Path で、Home・Projection の Directory と重ならず、git の Work Tree の最上位で、Marker を持つこと（Marker がなければ、`.git` しかなく Commit も Ref もない空の Clone だけを自分のものにします。`git clone --no-checkout` した Project の Clone や、Project の Clone の新しい Orphan Branch のように、Work Tree が空でも履歴のある Repository は `not_recovery_repository` で拒否します）。Branch に Upstream が要ります。満たさなければ何も書かずに失敗します（`check_repository:<理由>`）。
- Memory Projection は、その Marker の Lock を取り（実行中なら最大 120 秒待つ）、`.paw-memory-projection-incomplete` がなく、最後の実行が `memory.projection.completed` のときだけ写します（Decision 0038 の 9）。
- DB は `REPEATABLE READ, READ ONLY` の 1 つの Snapshot から、**列を名指しした SQL**（`recovery/source.py`）だけで読みます。Password Hash・Passkey・Session・各種 Token・`secret_handle`・Conversation・Embedding・Checkout の Path・Task の入力と Log・Audit は読みません。自由記述の Credential は `[REDACTED]` にします（Decision 0038 の 5 と同じ）。最後の防御として、Record のすべての文字列の値（Task の `head_commit` など）も書く前に同じ検出で置換します。
- Login 名が Credential の検出に当たる User は、Login 名を `redacted-<User ID の先頭 12 桁>` にして書きます。Restore はその名前で戻し、Owner が名前を付け直す手作業（「the Owner renames this user」）を表示します。
- Repository の名前・既定の Branch・Remote の URL の Credential も置換します。置換された Repository・Remote は Restore で戻さず、再登録の手作業として表示します。その Repository を指す Repo 単位の記憶も戻しません（下の Restore。[Decision 0061](../../docs/decisions/0061-restore-skipped-repository-memories.md)）。
- `pending_deletion` / `deleted` の User は削除記録（`id`・`status`）だけで、User Record・Quota・Member・`user` Scope の Memory・`memory/users/<id>/` を入れません。`session_only` の Version も入れません。
- 変わらない File は書き直さず、`manifest.json` も内容が変わったときだけ変えます。管理する名前だけを Stage し、**変更があるときだけ 1 Commit**、`HEAD` が Remote-tracking Branch と違うときだけ **Fast-forward の Push**（前回の失敗の Retry を兼ねる）。`--force` は使いません。Commit は Render した Bytes から専用の Index で作り（Work Tree や Checkout の Index からは作らない）、管理する名前の外は `HEAD` のままです。書いた後に File が書き換えられても、人が `git add` した `README.md` などが Stage されていても、Commit にも Push にも入りません（Stage されたまま残ります）。Branch は元の `HEAD` からだけ進めます（Compare-and-swap）。git は Hook なし（`core.hooksPath=/dev/null`）・呼び出し元の `GIT_*` なし・`GIT_TERMINAL_PROMPT=0`・Timeout（`PAW_RECOVERY_GIT_TIMEOUT_SECONDS`、既定 300 秒）で、出力は表示も記録もしません。
- 実行ごとに `audit_events` へ 1 行: `recovery.backup.completed`（`files=N written=N removed=N commit=0|1 push=0|1 redacted=N`）か `recovery.backup.failed`（`<step>:<code>`）。`resource_kind = recovery_backup_run`。終了コードは `0` 成功、`1` 拒否（同時実行など）、`2` 環境、`3` 失敗で、0 以外で `paw-recovery-backup-failure.service` が `crit` の Journal と `wall` を出します。
- 接続は `PAW_DATABASE_URL`（Application の Role。SELECT と `audit_events` の INSERT / SELECT だけ）です。

### Restore（`recovery-restore`、既定は Dry run）

新品の Install で、`alembic upgrade head` の後、`owner-setup` の**前に**実行します（Owner を作ると Workspace は空でなくなります）。**戻す先は空の Workspace だけ**で、既存の行を上書きも削除もしません。

```bash
# PAW_MIGRATION_DATABASE_URL（Table の Owner）と PAW_RECOVERY_REPOSITORY_DIR（直前に Clone した Recovery Repository）
python -m paw_backend.cli recovery-restore          # Dry run: 確認と件数と手作業の表示（書くのは Audit の 1 行だけ）
python -m paw_backend.cli recovery-restore --apply  # 1 Transaction で書く
```

- 元の確認: Marker、Clean な Work Tree、`HEAD` が Remote-tracking Branch と同じ（最後に Push された状態。`not_latest`）、`recovery_format_version` がこの Code の読める版、全 File の Checksum（列挙外の File も拒否）、Record の Key と型、削除中の User の個人データがないこと。先の確認: DB がこの Release の Head、Backup の Schema がこの Release の鎖にあること、対象の Table がすべて空であること（`target_not_empty`）。拒否は `recovery.restore.refused` の Audit の行（終了コード 1）だけで、Workspace のデータは書きません。
- Checkout の Lock は確認から書き込みと Audit の記録が終わるまで持ち続けるので、その間に Backup が Checkout を書き換えたり Push したりしません。
- Restore は確かめた Commit の Object から File を読みます（Work Tree は読まない）。`--apply` は対象の Table を Lock して空であることを確かめ直し、User・Quota・Project・Member・Repository・Remote・Memory・Version・Relation・Source（`conversation` を除く）と `recovery.restore.applied` を同じ Transaction で書きます。失敗は Rollback（`recovery.restore.failed`、終了コード 3）。Ctrl-C・SIGTERM で打ち切られた Restore も、結果をまだ記録していなければ `recovery.restore.failed`（`CancelledError`）を記録してから終わります（記録の最中なら記録を終えてから。終了コード 3）。Commit の最中に打ち切られると、Commit が済んでいて `recovery.restore.applied` の後に `recovery.restore.failed` が残ることがあります。そのため打ち切られたときの表示は「Rollback した」とは言い切らず、まず `audit_events` に `recovery.restore.applied` があるかを確かめるよう求めます。
- 戻さないもの（表示する手作業）: Credential（Owner は `sudo python -m paw_backend.cli owner-recover --confirm-owner-recovery`、他の Account は Decision 0032 の Reset）、Auth Policy（Owner が設定画面で Step-up して設定し直す）、Shared Connection（再登録）、Checkout（Clone し直し、各 User が `gh auth login`）、Task（Summary だけ）、`conversation` の Source、Audit。Restore の後に `memory-projection-run` を実行します。
- **飛ばした Repository の Repo 単位の記憶**（[Decision 0061](../../docs/decisions/0061-restore-skipped-repository-memories.md)、**Approved**）: 名前・既定の Branch の Credential を伏せ字にしたため戻さない Repository を指す `repo` Scope の Version を 1 つでも持つ記憶は、全体（すべての Version・Source・Relation。戻す記憶との間の Relation を含む）を戻しません。登録し直した Repository は新しい ID になり、古い `repo_id` の記憶には誰も届かないためです。Dry run と `--apply` の両方で、手作業の手順に Repository ごとに 1 行（伏せ字の名前、Backup の上の Repository の ID、記憶の件数と ID、Version・Relation・Source の件数）を表示します。**出力を保存し**、Repository を登録し直した後に、必要な記憶を Backup の `memory-records/<記憶の ID>.json` から新しい Repository の下に作り直してください（自動では付け直しません）。Audit の `recovery.restore.planned` / `applied` の `reason` には、Repository を飛ばしたときだけ `skipped_repos=N held_memories=N held_versions=N held_relations=N held_sources=N` を足します（`memories=` などは戻す件数）。Backup の外の削除記録の確認は、Backup に削除記録がなくても毎回表示します（最後の Push の後に始まった削除はどの記録にもないため）。Dry run の Audit の行を書けなければ、Dry run は失敗です（終了コード 3）。

### 制限と未確認の点

- 削除状態は「最後に Push された状態」の削除記録を適用します。Backup の外の削除記録（Decision 0043、PR #142）との突き合わせは後続です（Decision 0054 の 11）。
- `not_latest` は Clone の Remote-tracking Branch と比べるだけです。Restore の直前に Clone か `git fetch` をしてください。
- Restore した本文は `[REDACTED]` を含み得ます。Model / Router・Notification の設定はまだ形式にありません。
- 1 回の Backup は全件を読みます。件数が大きくなれば差分の方式が要ります。

### Test

`apps/backend/tests/test_recovery_*.py` と `recovery_support.py` です。`test_recovery_render.py`・`_backup.py` は DB を使わず、`tempfile` の Directory の Bare Repository とその Clone にだけ書きます（git は現在の User で実行し、Remote は Local の Bare Repository）。`test_recovery_postgres.py`・`_cli.py`・`_grants.py` は実 PostgreSQL（`PAW_TEST_DATABASE_URL`）を使い、未設定なら Skip します。`_grants.py` は Backup を非 Superuser の Application の Role で実行し、その Role では Restore できないことを確かめます。

## Deploy / Update / Rollback（PAW-068）

[Issue #54](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/54)。方式は [Decision 0079](../../docs/decisions/0079-deploy-update-rollback.md)（2026-10-08 Approved）。要件は [DEPLOYMENT_UPDATE.md](../../docs/DEPLOYMENT_UPDATE.md)。

- **Release Tool** [`deploy/release/paw_release.py`](deploy/release/paw_release.py)（標準 Library だけ。Host の `python3` 3.12 以上で動く）: Commit ごとの不変の Release（`/opt/paw/releases/<YYYYMMDD-sha12>/`、`release.json` に Schema の Head と Migration の鎖・互換性・Source の Digest）（Digest は `venv/`・Web の Build・`__pycache__` を数えない。root が Release の CLI を動かすと `.pyc` が書かれるため）、`/opt/paw/current` の Symlink の切り替え、更新前の確認、Update、Rollback、最初の Install、古い復旧点の削除。Build は呼んだ Shell の umask によらず umask `022` で動き（`uv` / `npm` も）、`os.replace` の前に Release の中を Directory `0755`・File `0644`（実行 Bit があれば `0755`）にそろえる（Symbolic Link はそのまま。Issue #348: umask 077 の Build で Release が 0700 になり、`paw` が `apps/backend` に入れず起動に失敗した）。Service の停止・起動・Health・通知は設定（[`release.example.toml`](deploy/release/release.example.toml)）の Command だけで行い、Tool 自身は `systemctl` / `sudo` を呼ばない。
- **DB 側の Command** `python -m paw_backend.cli deploy-*`（`paw_backend/cli/deploy.py`、`paw_backend/deploy/`。`PAW_MIGRATION_DATABASE_URL` で接続）: `deploy-status` / `deploy-precheck`（JSON）、`deploy-maintenance-begin` / `deploy-drain` / `deploy-maintenance-end`、`deploy-restore-point-create` / `-verify` / `-restore`。終了コードは 0（成功）・1（拒否）・2（環境）・3（失敗）。
- **保守**（Migration `0191`、`deploy_maintenance`、Application の Role は SELECT だけ）: 行がある間 `TaskQueue.claim_next` は何も渡さない（Task の作成と Queue への追加は受け付ける）。Running の Task は Full GPU Mode と同じ Policy の Hold（理由 `Deploy / Update maintenance`）で Node の終わりまで Drain し、終わりに自分が Hold した Task だけを同じ Priority で Queue に戻す。
- **復旧点**（Migration があるときだけ）: `pg_dump --format=custom`（0700 の `restore_point_dir`、Recovery Repository の外）、`PAW_DEPLOY_ADMIN_DATABASE_URL` で作る Scratch の DB への `pg_restore` で検証、戻すときは新しい DB に戻して名前を入れ替え（置き換えた DB は `<db>_replaced_<時刻>` として残る）。Scratch と復元の DB は `PAW_DEPLOY_RESTORE_TEMPLATE`（Superuser が用意した `vector` 入りの Template。[復旧点の Template](#復旧点の-templateissue-312)）の Copy。取得した後に User が削除されていれば Restore を拒否。Credential は `PG*` 環境変数で渡し、Command 行・出力・Audit に出さない。
- **互換な Migration**: Migration の File の `paw_compatibility = "expand"` は「一つ前の Release がこの Schema で動く」という宣言。間がすべて `expand` なら Rollback は DB を戻さない。宣言なし・`contract`・`data` は非互換（復旧点が要る）。新しい Migration は可能なら Table・Nullable な Column の追加などの `expand` にし、削除・改名は次の Release の別の Migration にする。

### Update の手順（`paw-release update <version>`）

1. 更新前の確認（1 つでも失敗すれば何も変えずに終了コード 1）: Release の Digest、進行中の操作がない、Disk の空き、**Target の Release を Unit の User が読める**（`/` から `apps/backend` と `venv/bin/python` までの Directory が Others から入れ、Release の中の Directory と File が Others から読め、`python` を Others が実行できる。`__pycache__` は除く。Issue #348）、`deploy-precheck`（DB、保守中でない、**`audit_events` の Partition が翌月末まで**（`audit-retention-check` と同じ）、Recovery Backup が 90 分以内に成功、`PAW_RECOVERY_REPOSITORY_DIR`）、Schema の互換性、設定の `precheck`（例: `paw-audit-retention.timer` と `paw-recovery-backup.timer` が有効）。
2. 保守の開始（新しい Task は始まらない）と Running の Task の Hold。
3. Drain（既定 900 秒）。終わらなければ中止して再開（終了コード 3）。`--stop-now` は待たずに進む。
4. Recovery Projection の最新化: 設定の `recovery_backup`（例は `systemctl start paw-recovery-backup.service`。Clone と Deploy Key を持つ `paw` で Timer と同じ Unit が動く。`paw-maint` は 0700 の Clone を読めない）。設定がなければ `backend_prefix` の User で `recovery-backup-run`。
5. 設定の `stop`（Backend と、DB に書く Timer）。
6. Migration があれば復旧点の作成と検証（失敗すれば元の Release を起動し直して中止）、`python -m alembic upgrade head`（新しい Release）。
7. `current` の切り替え、設定の `start`、Health（`deploy-status` の Revision と設定の `health`。既定 300 秒まで再試行）。
8. 成功: known-good に加え、保守を終えて Task を再開し、古い復旧点を消す（終了コード 0）。失敗: 新しい Release を止め、復旧点を戻し（Migration をした場合）、元の Release に切り替え、`post_restore`（`user-erasure-run`）、起動、Health、再開（終了コード 4）。戻せなければ保守のまま `notify` を実行して止まる（終了コード 5。直した後 `paw-release end-maintenance`）。

`paw-release rollback [--to <version>] [--restore-point <label>]` は known-good の Release へ戻す。間の Migration が `expand` だけなら Application だけ、そうでなければ戻り先の Head と同じ Revision の検証済みの復旧点が要る。

### 配置（承認の後、運用者が行う。root で）

前提: PostgreSQL 18 と pgvector、`uv`（`/usr/local/bin/uv`）、Node 24（`apps/web` は `>=24.21.0 <25` で `engine-strict`。Distribution の `nodejs` は古いことが多い（Ubuntu 26.04 は 22）ので、公式の Build を `/usr/local/lib/nodejs` に置く）。Host に `python3.13` がなくてもよい（`uv` が `/opt/paw/python` に入れる）。Build の Command と理由は [`release.example.toml`](deploy/release/release.example.toml) の `build` の注釈にある。

```bash
# System の User と Group（Unit の User=・Group= と各 README が前提にするもの）
install -d -o root -g root -m 0755 /var/lib/paw
useradd --system --user-group --home-dir /var/lib/paw --no-create-home --shell /usr/sbin/nologin paw  # Backend
useradd --system --no-create-home --shell /usr/sbin/nologin paw-maint  # Decision 0031 6
useradd --system --user-group --home-dir /srv/paw-llm --no-create-home --shell /usr/sbin/nologin paw-llm  # paw-llm-main.service
install -d -o paw-llm -g paw-llm -m 0750 /srv/paw-llm /srv/paw-llm/cache  # XDG_CACHE_HOME・VLLM_CACHE_ROOT など
groupadd --system paw-sandbox && usermod -aG paw-sandbox paw           # deploy/sandbox/README.md
useradd --system --user-group --no-create-home --shell /usr/sbin/nologin paw-egress  # deploy/egress
groupadd --system paw-cli-bridge                                        # deploy/cli-session/README.md
useradd --system --home-dir /var/lib/paw-agent-cli --create-home --shell /usr/sbin/nologin paw-agent-cli
usermod -aG paw-cli-bridge paw-agent-cli   # 唯一の Member（paw・paw-egress は入れない）

# Node 24（sha256 を nodejs.org の SHASUMS256.txt で確かめてから）
install -d -m 0755 /usr/local/lib/nodejs
tar -xJf node-v24.21.0-linux-x64.tar.xz -C /usr/local/lib/nodejs
chown -R root:root /usr/local/lib/nodejs/node-v24.21.0-linux-x64

install -d -m 0755 /opt/paw /opt/paw/releases
install -d -m 0700 /var/lib/paw/deploy
install -d -m 0700 -o paw-maint /var/lib/paw/restore-points
cp deploy/release/paw_release.py /usr/local/sbin/paw-release && chmod 0755 /usr/local/sbin/paw-release
cp deploy/release/release.example.toml /etc/paw/release.toml        # Path・Port・Unit 名を合わせる
# /etc/paw/deploy.env（chmod 600、root）: PAW_MIGRATION_DATABASE_URL、PAW_DATABASE_URL、
# PAW_RECOVERY_REPOSITORY_DIR、PAW_DEPLOY_ADMIN_DATABASE_URL、PAW_APP_DATABASE_ROLE、
# PAW_DEPLOY_RESTORE_TEMPLATE=paw_restore_template（下の「復旧点の Template」で作る）など
# /etc/paw/backend.env（root:paw 0640）: PAW_DATABASE_URL など。Port 8000 が他で使われていれば
# PAW_PORT=<空いている Port> を置き、release.toml の health の URL も同じ Port にする
cp deploy/systemd/*.service deploy/systemd/*.timer /etc/systemd/system/
systemctl daemon-reload
paw-release build --repo /srv/paw/source --commit origin/main
paw-release install <version>
# Audit の保存期間（Decision 0031、Issue #54 のコメント）と他の定期実行
systemctl enable --now paw-audit-retention.timer \
  paw-memory-projection.timer paw-user-erasure.timer paw-release-prune.timer \
  paw-backend.service
# Recovery Repository を用意した後（下の順序）
systemctl enable --now paw-recovery-backup.timer
python3 /usr/local/sbin/paw-release precheck <next version>   # Timer と Partition の確認を含む
```

**Recovery Backup の順序**: `paw-recovery-backup.timer` は Recovery Repository（専用の Private Repository、`paw` の Deploy Key、Checkout、`/etc/paw/recovery-backup.env` と `deploy.env` の `PAW_RECOVERY_REPOSITORY_DIR`。[`paw-recovery-backup.service`](deploy/systemd/paw-recovery-backup.service) の注釈と [Recovery Repository](#recovery-repositorybackup--restore)）を用意してから有効にする。用意する前に `paw-release install` するときは、`/etc/paw/release.toml` の `start` と `precheck` から `paw-recovery-backup.timer` を外しておき（`stop` には残してよい）、用意した後に Timer を有効にして戻す。外さないと `install` の `start` が Timer を起動し、毎回の失敗で `crit` の通知が出る。`deploy-precheck` は 90 分以内の Recovery Backup の成功を求めるので、Recovery Repository を用意するまで `paw-release update` は拒否される。

`/opt/paw/releases` は root が所有し、Backend の User（`paw`）にも `paw-maint` にも書き込ませない。復旧点の Directory は `backend_prefix` の User（例 `paw-maint`）の 0700。

### 復旧点の Template（Issue #312）

Dump は `CREATE EXTENSION IF NOT EXISTS vector` と `COMMENT ON EXTENSION vector` を含む。`vector` は Superuser しか作れず（Trusted ではない）、Extension への Comment は Extension の Owner しか書けないので、Superuser でない `paw_owner` は `template0` の Copy に Dump を戻せない（`permission denied to create extension "vector"`）。`paw_owner` を Superuser にはしない。代わりに Human が一度だけ `postgres` で Template を作る:

```bash
# 1. paw の Encoding・Locale と Extension（plpgsql の他は vector だけのはず）と、その Version・Schema
sudo -u postgres psql -d postgres -c "SELECT pg_encoding_to_char(encoding), datlocprovider, datcollate, datctype FROM pg_database WHERE datname = 'paw'"
sudo -u postgres psql -d paw -c "SELECT extname, extversion, extnamespace::regnamespace FROM pg_extension"
# 2. Template（Encoding・Locale は 1 と同じにする。違えば LOCALE '<datcollate>' などを足す）
sudo -u postgres psql -v ON_ERROR_STOP=1 -d postgres <<'SQL'
CREATE DATABASE paw_restore_template TEMPLATE template0 ENCODING 'UTF8';
\c paw_restore_template
-- 1 の Version と違えば VERSION '<extversion>' を足す
CREATE EXTENSION vector WITH SCHEMA public;
\c postgres
ALTER DATABASE paw_restore_template WITH IS_TEMPLATE true;
REVOKE CONNECT, TEMPORARY ON DATABASE paw_restore_template FROM PUBLIC;
SQL
# 3. /etc/paw/deploy.env（root、0600）に 1 行足す
echo 'PAW_DEPLOY_RESTORE_TEMPLATE=paw_restore_template' >> /etc/paw/deploy.env
```

- `IS_TEMPLATE` の Database は `CREATEDB` を持つ Role が Copy できる（Owner でなくてよい）。`REVOKE CONNECT` は誰かが Template に接続して Copy を止めることや、Table を足すことを防ぐ（Copy した DB の権限は Template から引き継がれない）。
- 設定すると、検証と復元の DB は Template の Copy で、`pg_restore --use-list` は Dump の `EXTENSION` と `COMMENT - EXTENSION` の行を除く。戻す前に Copy が「Dump が作る Extension を全て持ち、それ以外（`plpgsql` を除く）を持たず、Table がない」ことを、戻した後に Extension が揃っていることを確かめる。満たさなければ `restore_template_extension_missing` / `_unexpected_extension` / `_not_empty` / `_missing` / `_not_a_template` で止まる（Migration を始めない）。
- 未設定で Dump が Superuser にしか作れない Extension を含み、Role が Superuser でなければ、`pg_restore` の前に `extension_needs_restore_template` で止まる。
- Migration が Extension を足したとき、または `ALTER EXTENSION vector UPDATE` で Version を上げたときは、Template にも同じことをする（`ALTER DATABASE paw_restore_template WITH IS_TEMPLATE false` → 変更 → `IS_TEMPLATE true`）。
- **最初の 1 回の注意**: `paw-release update` は復旧点の作成・検証と、Update の中の Rollback の復元を、**今動いている（`current` の）Release** の Command で行う。この修正を含まない Release が `current` の間は、Template を用意しても検証は `restore_failed` のままになる。まず Migration のない Update（復旧点を取らない）で修正を含む Release に替える（同じ Schema の Head の Commit に修正を Cherry-pick した Release）か、修正を含む Release を `current` にしてから Migration のある Update をする。

### 制限と未確認の点

- 実際のサーバーではまだ動かしていない（Decision 0079 は 2026-10-08 に承認。本番への配置は「配置」の手順で Human が行う）。Test は一時 Directory と Fake（Service、Health、`pg_dump` / `pg_restore`）。`pg_dump` / `pg_restore` の実物では、作業環境の Docker（`pgvector/pgvector:pg18` の Client）で全 Schema の作成・検証・名前の入れ替えを手で確かめた。Superuser でない Role と `vector` の Template での検証と復元（Issue #312）は、実物の `pg_dump` / `pg_restore` が Server の Major Version で Host にあれば `RealToolsExtensionTest` が確かめる（CI の Runner にはないので Skip。Fake では `NonSuperuserExtensionTest`）。
- 「Update available」の通知、Model の Update（Application と独立。`paw-llm-main.service` は別）は後続。
- `install` は既存の DB の復旧点を取らない（Tool を使う前の配備から移るときは手で `pg_dump` を取る）。

### Test

`tests/test_deploy_release.py`（Tool。Fake の世界で手順の順序・失敗・Rollback・互換性・Lock・Build と不変性）、`tests/test_deploy_maintenance.py` / `test_deploy_maintenance_migration.py`（保守と Migration 0191）、`tests/test_deploy_restore_points.py` / `test_deploy_cli.py`（復旧点と Command。実 PostgreSQL が要る Test は `PAW_TEST_DATABASE_URL` がなければ Skip）。

## DAG Agent Orchestrator

[PAW-034](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/30)（Revision `0034`、`paw_backend/orchestrator/`）で実装しました。設計は [要件](../../REQUIREMENTS.md)の「Agent Orchestration / Parallel-first execution」に従い、要件が決めていない選択（Plan の形、Role の上限、Escalation の段、並列数、結果の大きさ、Sub-Agent の予算、Sweep の周期）は **[Decision 0021（Approved、2026-09-26）](../../docs/decisions/0021-dag-orchestrator-policy.md)** にまとめ、人間が承認しました。数値は暫定値として承認されたもので、`orchestrator/limits.py` と Test の期待値で変えられます（DB の CHECK に書いた項目を除く）。
**HTTP の Endpoint はありません**（Session は PAW-022）。Orchestrator は Worker Process が `Orchestrator.run_once` / `serve` で駆動し、Agent の Runtime は Protocol で、実際の Codex / Claude / Local の Runtime は別の Issue です（Test は Fake の Runtime で動かします）。認可は行いません（Task の権利は呼び出し側が渡す `TaskAuthority`）。
Migration `0034` の `down_revision` は `0041` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087 → 0022 → 0083 → 0043 → 0030 → 0027 → 0071 → 0086 → 0088 → 0023 → 0041 → 0034`。その後に `0108` が続く）。Revision ID は Issue 番号で、鎖の順序ではありません。他の PR が先に Merge されたら、統合時に鎖をつなぎ直します（`down_revision`、Migration の Docstring の `Revises`、`tests/test_orchestrator_migration.py` の `PREVIOUS`、この文を同時に変えます）。

```text
Queue の Entry を Claim ─→ Task を Start（または、死んだ Worker の Run を引き継ぐ）
   │                         │
   │   Lease を Heartbeat で確認 ─→ Runtime の Timer を開始（Lease を持つ Worker だけ）
   ▼
DAG がなければ Planner に分解させ、Plan を検査して保存 ─→ DAG を引き継ぐ（epoch + 1）
   ▼
Loop:  Task の状態を読む ─→ 準備のできた Node を並列に起動（Budget の確認つき）
        ─→ 終わった Node を順に処理（成功: 結果を保存 / 失敗: Retry・別の方法・Escalation・見放す）
   ▼
DAG の判定 ─→ 成功: Task を evaluating へ / 失敗: Task を failed へ / 予算・Loop: Task を waiting へ
```

| Module | 内容 |
| --- | --- |
| `plan.py` | `Plan` / `PlanNode`: Planner の出力の検査（Cycle、上限、Role の上限、`agent` の形）と、決定的な位相順 |
| `result.py`、`jsonvalue.py` | `NodeResult`（構造化された結果）と、大きさを制限した JSON |
| `scheduling.py` | 純粋関数の Scheduler の規則: 準備のできた Node、失敗の伝播、DAG の判定 |
| `domain.py`、`limits.py` | Role・状態の Enum、Role ごとの Capability の上限（データ）、上限の定数 |
| `models.py`、`store.py`、`records.py`、Migration `0034` | DAG の永続化と Fencing（SQL だけ。方針は持たない） |
| `runtime.py` | `AgentRuntime` の Protocol、`NodeAssignment`、`NodeOutcome`、`NodePlacement` の Protocol |
| `placement.py`、`audit.py`、Migration `0133` | Node の試行の Placement の記録（`NodePlacementHandle`、内容の指紋）と、Cloud の外部送信の `audit_events` の行（Issue #133） |
| `plan_calls.py`、Migration `0281` | Planner の呼び出しの記録（`agent_plan_calls`、`PlanCallStore`、`PlanCallPlacementHandle`。Issue #297、Decision 0099 の 3） |
| `reviews.py` | Backend が書き込む Task の Plan に足す 2 つの必須の Review（`paw-review-claude` / `paw-review-codex`）、`paw-` の Key の拒否、独立の規則で避ける Agent（Issue #297、Decision 0099 の 5） |
| `scope.py`、`authz/delegation.py` | 子 Agent の Grant と Scope を親のものから導く（広げられない） |
| `gateway.py` | Node へ渡す Tool（`NodeToolGateway`）と Budget（`NodeBudgetHandle`）、Broker の `BudgetProvider`（`TrackerBudgetProvider`）と `LeaseVerifier`（`QueueLeaseVerifier`、Issue #126） |
| `orchestrator.py` | `Orchestrator`: 上の全てを組み立てる |
| `project_sweep.py` | 削除待ちの Project の Task を周期的に止める `ProjectTaskStopLoop` |

### Plan（Task を Dependency DAG へ分解する）

Planner が返す JSON を `Plan.from_mapping` が検査します。**Plan を作った時点で全て検査される**ため、`Plan` の Object は常に受け入れ可能です。Cycle（`cycle`）、未知・自己・重複した依存、Node・依存・Edge・鎖の長さの超過、大きさの超過、未知の Field（綴りの誤りが「依存なし」にならないため）、Role の上限を超える Capability の要求は、固定の理由 Code（`PlanReason`）の `InvalidPlanError` になり、何も保存しません（エラー文に Plan の内容は含めません）。Node の順序は決定的です（Kahn 法。同時に進める Node は Plan に書かれた順）。

| 項目 | 上限（暫定。Decision 0021 の 1） |
| --- | --- |
| Node | 1〜32。1 Node の依存 8、全体の Edge 96、鎖の長さ 16 |
| `key` | `[a-z][a-z0-9_-]{0,31}`。`title` 100 文字（1 行）、`goal` 4,000 文字 |
| `input` | JSON Object で 16 KiB（UTF-8 の Byte）、入れ子 8 段 |
| Plan 全体 | Plan を Compact な UTF-8 の JSON にした大きさが 128 KiB まで（`Plan.encoded_bytes`。**Byte で数え**、`key`・`title`・`goal`・`input`・依存・Capability 名・Repository の ID を全て含みます。4 Byte 文字は 4 Byte です）。`agent_dags.plan_bytes` に記録し、DB が範囲を CHECK します |
| `required`（既定 true） | 全て false の Plan は拒否 |

Plan の提出は `Orchestrator.submit_plan(task_id, plan)`（Task の現在の試行の DAG として保存。1 試行に 1 回）か、DAG がなければ Planner Role の Runtime を Orchestrator が呼びます（2 回まで。2 回目は Planner の Ladder の次の Agent）。**新しい Node を提案できるのは Planner の最初の呼び出しだけ**で、他の Node が Plan を返すと失敗として扱います。

### Role・Grant・Scope（Sub-Agent は親を超えない）

| Role | Capability の上限（`domain.ROLE_CEILING`） | Credential Handle |
| --- | --- | --- |
| Planner / Researcher / Reviewer | `project.read`、`project.memory.use`、`shared_memory.read`（**読み取り専用**） | なし |
| Worker | 上記 + `project.task.run`、`project.repo.write` | Task の Handle |

- **Grant**: `authz.derive_child_grant(parent, child_agent_id, capabilities, project_ids)` が子 Agent の Grant を作ります。Capability も Project も**親の部分集合**だけで、親が持たないものを求めると `GrantEscalationError`（削らずに拒否）、委任不可の Capability（`agent.use` など）と親自身の ID も拒否します。`is_subgrant(child, parent)` で判定できます。Node の Grant は「Role の上限 ∩ Plan が求めたもの ∩ 親の Grant」で、Plan が親の持たないものを求めた Node は失敗します（再試行しません。`GrantEscalation`）。Sub-Agent の ID は Task・Node・試行から導きます（`uuid5`）。試行は Task の Run（`TaskRun` の試行と Retry 回数）を含めて数えるので、Restart や Retry の後の同じ Node・同じ試行番号も別の Agent です。Planner の試行は計画する Worker ごとに数えるため、Queue Entry の Claim（Entry の ID と `claim_count`）も含めます（引き継いだ Worker の Planner も別の Agent）。`agent.use` / `project.agent.use` は**委任不可のまま**です（Decision 0004。委任可能にするのは Agent が起動を要求する Tool を作るときの新しい Decision。0021 の 9）。
- **Scope**: `derive_child_scope(parent_scope, role, repositories)` が親の `TaskScope` を狭めます。Repository は Plan が求めた Working Set の一部（外の ID は `ScopeEscalationError`）で、ACL と Remote は親の値のまま、読み取り専用の Role には Credential Handle を渡しません。`scope_within(child, parent)` は Orchestrator が導いた Scope ごとに確認し、Test が手で作った広い Scope も検出します。
- **予算**: Sub-Agent の予算は**親 Task の予算の共有 Pool**で、Node ごとの予算は持ちません。Node の消費は全て親 Task の `budget_usages` へ記録されます（下の「予算」）。

### 実行（Parallel-first、決定的な Scheduler）

- **準備のできた Node（依存が全て成功した Node）を、`ordinal` の小さい順に、`max_parallel_nodes`（既定 4）まで並列に起動します。** 並列数の上限は静的で、要件の動的な並列数は PAW-036（GPU / Resource Scheduler）の担当です。
- 1 つの Run の書き込みは 1 つの Loop（`_drive`）が順に行い、終わった Node は Node の順に処理します。同じ DAG は同じ順で起動されます。時計は注入する `Clock`（Heartbeat、Poll、Back-off、Node の Timeout）で、Test は手で動かします。
- **Task の状態を、Node の終了ごとと Poll（既定 2 秒）に読みます。** `cancelled`（Cancel と Stop Now）は走っている Node を即座に止めて DAG を `cancelled` にし、`failed`（外部の Fail）は Node を `ready` に戻し（Retry が続きから実行）、`paused` は新しい Node を起動せず走っている Node は終わらせてから止め（Resume されたら再開）、Retry / Restart で Run が替わったら（`superseded`）何も書かずに止まります。Resume と `unblock` の後の再 Enqueue は呼び出し側（API 層）が行います。
- Node の 1 回の試行は `node_timeout_seconds`（既定 30 分）で打ち切ります。
- **Planner の実行中も、同じ周期（Poll）で Task の状態と Budget 全体を読みます。** Planner の Timeout が `runtime_seconds` の上限より長くても、返らない Planner が上限を超えて走り続けることはありません。上限を超えたら Planner を Cancel し（Planner の呼び出しは終わり、DAG は作られません）、Decision 0007 の規則で Task を止めます（`retries` は `failed`、それ以外は `waiting`（理由 `user`）。Entry は完了）。Task の終了（Cancel など）・Run の交代・Lease の喪失も Planner を止めます（Lease の喪失は Poll を待ちません）。`paused` は Node と同じく Planner を終わらせてから止め、上限の直前に返った Plan は普通に実行され、上限の後に返った Plan は保存したまま Node を 1 つも起動しません（`test_orchestrator_runtime_budget.py` の `PlannerRuntimeBudgetTest`）。
- **Budget は Loop が起きるたびに全部確認します**（Node の終了ごと、Poll ごと）。`runtime_seconds` は Tracker の中で増えていき、どの Node も報告しないため、これがなければ上限を超えて走り続ける Node（終わらない Node を含む）を止められません。上限を超えたら、**終わったばかりの Node の結果を先に保存し**、走っている Node を Cancel し（試行は `interrupted`、Node は `ready` に戻る。次の Run が続きから実行する）、新しい Node を起動せず、Decision 0007 の規則（`retries` は Task を `failed`、それ以外は `waiting`（理由 `user`））で Task を止めます（`test_orchestrator_runtime_budget.py`）。
- **Task への終了の Command（`begin_evaluation`、`fail`、`wait`）と Start は、その Run に限って発行します。** 毎回 Task を読み直し、Run（`TaskRun`）が違えば型付きの `StaleAttemptError` / `StaleRunError` で何も書かず、そうでなければ読んだ Version を `expected_version` に付けて 1 つの Transaction で比較と遷移を行います（同じ Run のまま Version だけが動いたときは、読み直して最大 5 回まで再判定）。最後の `_watch` の後に、Task が `fail` → Retry → Start されても、古い Run の Command は新しい Run に届きません（Barrier で窓を再現する `test_orchestrator_fenced_commands.py`）。Start は Snapshot の Version で発行し、変わっていれば（その Entry を Claim した Run はもうない）Entry を完了して何も始めません。Start を Project の Gate が拒否した（Project が Active でない、または Gate の Lock が時間内に取れない。Issue #83、Decision 0020）ときは、Entry を Queue へ**戻します**（完了すると、Claim される Entry のない `queued` の Task が残るため。下の Gate の段落）。
- **Run が終わるとき、`running` の Task に仕事が残らない状態を作りません。** Task は `evaluating` / `failed` / `waiting` / `paused` へ進むか、Entry を Claim されたまま残して Lease の失効で次の Worker に引き継がせるかのどちらかです。予期しない Error や状態（たとえば DAG が `cancelled` なのに Task が `running`）は、固定の Reason（`The orchestrator stopped on an unexpected error`）で Task を `failed` にし（`RunOutcome.ERROR`。Error の型名だけを Log に出します）、その `fail` も書けないとき（DB に届かない）は Entry を完了せず、Lease の失効で次の Worker が引き継ぎます（`test_orchestrator_recovery.py`）。

### Node ごとの Retry / Escalate

Node が失敗するたび（Runtime が失敗を返す、例外を送出する、Timeout、`NodeOutcome` でない値を返す）、Orchestrator は次の順で判断します。

1. 失敗の文字列を**整形**（`format_failure_text`: UTF-8 にできない文字を置換）してから `LoopDetector.record_failure` へ渡します（Decision 0007 の 9。Surrogate を含む文字列は拒否されるので、整形を忘れると Loop 検知に入りません）。`step` は Node の `key`、`attempt` は Task の試行、`approach` は Node の方法の番号です。Error の Class 名は固定の名前に減らします（Adapter の独自の Class は `AdapterError`）。**失敗の文字列は保存も Log もしません**。Node の試行の記録は Class 名と Signature（Hash）だけです。
2. いまの Budget の判定と Loop の判定を `decide_next_action` に渡します（Budget が Loop に優先）。再試行する失敗（再試行してよく、段の試行が残る、または Loop の判定が Escalation）にだけ、`retries` を 1 つ足した予定の判定をもう一度行い、その分を記録し Back-off を置きます。再試行できない失敗は `retries` を使わないので、Counter が上限ちょうどでも Task を止めません（必須でない Node の失敗で、必須の Node が全て成功したときは DAG が成功します。`test_orchestrator_failures.py` の `RetryReservationTest`）。

| 判断 | Node の行き先 |
| --- | --- |
| `CONTINUE` | 同じ Agent・同じ方法で再試行（1 つの段で 6 回まで。超えたら失敗） |
| `TRY_ALTERNATIVE` | `approach` を 1 増やして再試行 |
| `ESCALATE_AGENT` | 次の段（Ladder の次の Agent）へ。`approach` も増やし、その段の試行を数え直す |
| `WAIT_FOR_USER`（Budget、Loop で上位がない） | Node を残して Run を止め、Task を `waiting`（理由 `user`） |
| `FAIL`（`retries` の超過） | Node を失敗にして Run を止め、Task を `failed` |
| `retryable=False` の失敗 | 再試行せず Node を失敗にする |
| `escalate=True` の失敗（Decision 0083 の 4） | 上の段があり、`MAX_APPROACH` と Budget が許すなら、Loop 検知と代替（`TRY_ALTERNATIVE`）を待たずに `ESCALATE_AGENT`。上の段がなければ今までどおり。Planner の失敗では普通の失敗と同じ |

再試行の前に Back-off（`retry_backoff_seconds`、倍で最大 60 秒）で待ちます。Escalation の段は `OrchestratorConfig.ladders`（Role ごとの Agent の並び）です。

**失敗の伝播（要件の Dependency / failure isolation）**: 失敗した Node に依存する Node（推移的）だけが `blocked` になり、独立した Node は最後まで実行します。実行できる Node がなくなったとき、`required` な Node が全て成功なら DAG は `succeeded`（Task は `evaluating`。**完了は Evaluator の責務**）、そうでなければ `failed`（Task は `failed`。Retry が失敗・Blocked の Node を開き直す）。

### 構造化された結果の受け渡し

`NodeResult`（`summary` 必須、`changed_files`、`commit`、`test_result`、`discovered_facts`、`dependency_notes`、`unresolved_questions`、`confidence`、`artifacts`。要件の「Subtask output例」）。未知の Field、NUL / Surrogate を含む文字列、長すぎる List は拒否し、1 つの結果は JSON で 32 KiB まで（DB の CHECK は 64 KiB の予備）。Node は**直接の依存の結果だけ**を `NodeAssignment.upstream` として受け取ります（会話履歴は渡しません）。`test_result` は奥まで読み取り専用です（Object は `MappingProxyType`、List は Tuple）。同じ結果を受け取る複数の Node の 1 つが中身を変えて、他の Node や保存された記録が見るものを変えることはできません（`to_json` は新しい普通の `dict` / `list` を返します）。受け入れた Plan の Node の `input`（`PlanNode.input`）も同じく奥まで読み取り専用です（`to_mapping` と保存は新しい普通の写し）。

### Runtime の契約

```python
class AgentRuntime(Protocol):
    async def run_node(self, assignment: NodeAssignment) -> NodeOutcome: ...
```

`Orchestrator(...)` を作るとき、全ての Runtime を `validate_runtime`（`async run_node` が 1 引数か）で検査し、Ladder が名前を挙げる Agent の Runtime がなければ失敗します。`NodeAssignment` は Goal・Input・上流の結果・Agent の Label・試行と方法の番号と、`tools`（Tool の呼び出し）、`budget`（消費の報告）を持ちます。**Runtime は Broker、Runner、`TaskContext`、Grant、Scope、DB 接続を受け取りません。** `NodeStopped`（Task が終わった、Lease を失った、Budget が尽きた）は Runtime が通さなければなりません。`NodeOutcome.succeeded(result, plan=...)` / `NodeOutcome.failed(error_class, message, retryable=..., escalate=...)`（`escalate=True` と `retryable=False` は同時に付けられません。`InvalidOrchestratorArgumentError`）。

### Placement（Node をどこで走らせたか。Issue #133）

Decision 0037 の 14（Approved）は、Cloud（Codex / Claude）へ回した Node の実際の Placement を Orchestrator の記録（Audit）に残すこと、それまでは `CloudPolicy` を注入しないことを決めました。記録の方式は **[Decision 0048（Approved）](../../docs/decisions/0048-node-placement-audit.md)** で決めました（2026-09-29 に承認）。

- DAG の Node の試行の `NodeAssignment` は `placement`（`NodePlacementHandle`）を持ちます（Planner の呼び出しは試行の行がないので `None`）。Runtime は、Node を走らせる**前に** `await assignment.placement.record(ExecutionPlacement.CLOUD, agent="codex", model="gpt-5-codex")` のように 1 回だけ記録します（`local_gpu` / `local_cpu` / `cloud`。Agent は `[a-z][a-z0-9._-]{0,63}`、Model は `[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,127}` の識別子）。
- `DagStore.record_placement` が、試行の行（`agent_dag_node_attempts`）の `placement`・`placement_agent`・`placement_model`・`placed_at` に書きます。結果と同じく `epoch`・Task の Run・試行で Fencing し（`StaleDagEpochError` / `StaleRunError` / `StaleNodeAttemptError`）、1 回だけです（2 回目は `InvalidOrchestratorArgumentError("placement")`。DB の Trigger `tr_agent_dag_node_attempts_placement_once` も、記録された Placement の変更を誰が書いても拒否します）。
- **Cloud のときは外部送信の Audit**: 同じ Transaction で `audit_events` に 1 行を足します（`action` `orchestrator.cloud_send`、`reason` `cloud_placement`、`resource_kind` `task`、`resource_id` Task、`project_id`、`actor_id` Task の委任者、`actor_role` `system`、`agent_id` Node の Agent ID。`details` は NULL で、Decision 0023 の登録簿は変えません）。試行の行には、Orchestrator が Node に渡した内容（Key・Role・Title・Goal・Input・上流の結果）の SHA-256（`content_fingerprint`）と UTF-8 の大きさ（`content_bytes`）と、その行の ID（`placement_audit_id`）を残します。内容そのものは残しません。Placement と Audit の行は一緒に Commit されるか、どちらも残りません。**`record` が失敗したら Runtime は送りません**（`HybridRuntime` は `ComputeUnavailable`、Retry 可）。
- 記録しない Runtime（Fake や、Cloud へ回さない Runtime）の試行は、Placement が NULL のままです。

### Tool Broker との接続（Decision 0006 の条件）

| 条件 | 実装 | Test |
| --- | --- | --- |
| 終了した Task へ Tool 呼び出しを渡さない（承認を要しない呼び出しも） | `NodeToolGateway.call` が、**全ての**呼び出しの直前に `TaskActivityProvider.check`（本番は `PostgresTaskActivity`）を確認し、`ACTIVE` 以外・不明・エラー・Timeout は `NodeStopped`（Broker へ渡さない） | `test_orchestrator_control.test_a_cancelled_task_is_never_handed_a_tool_call`、`test_orchestrator_tools.test_an_approval_of_a_task_that_ends_is_revoked_and_no_call_follows` |
| Lease を失った Worker の Tool 呼び出しを実行しない（Issue #126、Decision 0046） | `Orchestrator._context` が、その Worker の Claim を `TaskContext.lease`（`QueueLease.of(entry, worker_id)`）に入れ、Broker が**全ての**呼び出しで `QueueLeaseVerifier` に尋ねる。`lease_lost` の拒否は `NodeToolGateway` が Run の Guard を `LEASE_LOST` で止め（同じ Run の他の呼び出しも渡さない）、Run は Heartbeat が Lease を失ったときと同じく `LEASE_LOST` で終わる。`lease_unavailable` はその呼び出しだけを拒否する（Lease の判断は Heartbeat） | `test_orchestrator_lease_fencing`（引き継ぎ・同じ Worker ID の再 Claim・期限切れの後の呼び出し、承認を開かない、2 つの Worker の同時実行） |
| `TaskContext.run` は `TaskSnapshot.run` / `TaskEvent.run` から組み立てる | Start の `TaskEvent.run`（または引き継ぐ Run の `TaskSnapshot.run`）を `TaskContext.run` に使う。Retry の後は新しい Run | `test_orchestrator_tools.test_a_node_reaches_the_tools_through_a_context_the_backend_built`、`test_a_retried_task_hands_its_new_run_to_the_broker` |
| 書き込む Repository は `TaskScope.repositories`、Remote を登録する | 呼び出し側の `TaskAuthority.parent_scope(task)`（**Working Set の Seam**）。各 Repo の役割は #85 が保存する Working Set から `tools.scope.with_working_set_roles(..., working_set)` で付け、Broker は呼び出しのたびに**今**保存されている役割で許可する（`use_gate` に `TaskService`）。`ScopedRepository`（Worktree、解決済みの ACL、Remote、役割）は Node の Scope へ**そのまま**渡り、どの Node の役割も Working Set を変える Capability を持たない。Remote のない Repository では URL を伴う呼び出しが通らない（Broker の既定拒否） | `test_a_url_passes_only_under_a_registered_remote_of_the_working_set`、`test_a_repository_without_a_registered_remote_lets_no_url_through`、`test_the_stored_working_set_role_caps_what_a_node_may_do`、`test_the_working_set_role_of_a_repository_reaches_the_node_unchanged` |

`TaskContext` は**呼び出しごとに**作り直します（`TaskAuthority` を毎回呼ぶ）。ACL を狭める、Project を Archive する、Grant を縮めるは、次の呼び出しから効きます（`test_an_acl_narrowed_meanwhile_takes_effect_on_the_next_call`）。承認を要する呼び出しの承認は、Task の終了で取り消されます（`TaskService(listeners=[approval_service.revoke_on_task_end])` を配線した構成を Test しています）。

### Queue・Budget・Loop との接続（Decision 0007 の条件）

- **Lease を持つ Worker だけが `BudgetTracker.start_runtime` を呼ぶ**: Run は、Task を読んだ後と、**`start_runtime` の直前にもう一度**、`TaskQueue.heartbeat` で Lease を確かめます。Task の開始（`_begin_task`）と Budget の確認は Lease より長くかかり得て、その間に Lease が切れて別の Worker が Entry を Claim すると、`BudgetTracker`（Queue を読まない）は古い Worker の `start_runtime` で新しい Worker の Timer の Session を引き継いでしまうためです。Lease を失った Worker は `start_runtime` に到達しません（`test_a_worker_whose_lease_has_expired_does_nothing`、`TimerStartTest`）。**Timer の開始は Lease の証明と 1 つの Transaction** です（`Orchestrator._start_runtime_with_lease`: `BudgetTracker.start_runtime_in(session, task_id, run=)` が Task の行を `FOR SHARE` で Lock して Run を確かめ Timer を始め、`TaskQueue.heartbeat_in` が Entry の行を Commit まで Lock して Lease を判定・延長。Lock の順は Task → Budget の行 → Entry）。前の呼び出しの応答がどれだけ遅れても、Lease を他の Worker に渡した後の古い Worker が Timer を始めたり新しい Session を奪ったりすることはありません（`test_the_timer_is_started_only_together_with_a_valid_lease`）。Run の最初の Lease の証明にも Heartbeat と同じ期限があります。Run 中は周期的に Heartbeat し、**Lease を失う（3 回続けて Heartbeat に失敗する場合も）と Node を止めて、何も書かずに終わります**。**Heartbeat の 1 回ごとに期限**（間隔の半分。注入された Clock）があり、接続の取得や Query が止まった Heartbeat も失敗として数えて Cancel します。さらに、最後に成功した Lease の証明の開始から `heartbeat_seconds × 3`（Lease より短い）を過ぎたら、失敗の回数によらず Run を失ったとします。こうして Lease が切れて別の Worker が Claim できるようになる前に、必ず Run を止めます（`test_a_heartbeat_that_hangs_loses_the_run_before_the_lease_expires`）。DAG のループ自身が Database の呼び出しで止まっていても、Run を失ったら `heartbeat_seconds` の猶予の後にループを Cancel し（走っている Node も Cancel）、`LEASE_LOST` で終わります（`Orchestrator._drive_until_lost`、`test_a_run_stuck_in_the_database_is_stopped_when_the_lease_is_lost`）。`stop_runtime` は `start_runtime` が返した世代で呼びます（新しい Session に奪われたら `StaleRuntimeSessionError` を無視）。**`stop_runtime` が失敗したら（一時的な Database の Error など）、Entry を完了しません。** 完了した Entry は二度と Claim されないので、Timer が `running_since` を残したまま Runtime を数え続けてしまうためです。Entry は Claim されたまま残り、Lease が切れた後に Claim した次の Worker が、Task がもう走らない（`evaluating` / `failed` / `waiting` / `paused` など）なら、Lease を確かめてから Session を引き継いで止め（`start_runtime` → `stop_runtime`。`running_since` を保つので、時間は失われず二重にも数えられません）、止められたときにだけ Entry を完了します。止められなければ Entry をまた残します。Task が `running` のままなら、次の Worker が Run を引き継ぎます（`RuntimeTimerStopFailureTest`）。
- **Entry の終わり方（`TaskQueue.finish`）**: Worker は Entry を `complete` せず `finish` で終えます。Task の行を `FOR SHARE` で読み（Task の Command と同じく Task → Entry の順に Lock）、Task が Worker を必要とする状態（`queued` / `running`）なら Entry を返し（`queued` に戻し、順番は保つ）、それ以外なら完了にします。Entry が Claim されている間に Retry・Restart・Resume・Unblock が Commit されると、呼び出し側の `enqueue` は 1 Task 1 Entry の Index で拒否されるので、その Entry が Task を受け持ちます（`running` なら次の Worker が Run を引き継ぎます）。「Worker を必要とする Task に有効な Entry がない」状態は作りません（`test_orchestrator_handover.py`）。
- **Budget の Preset と Entry は 1 つの Transaction**: `enqueue_task` は `TaskQueue.enqueue_in` と `BudgetTracker.set_preset_in` を同じ Transaction で行います。負けた・重複した Enqueue（`TaskAlreadyQueuedError`）は Budget を変えず、Budget のない Entry が Claim されることもありません。
- **`waiting` は穏やかな停止**: 他の誰か（承認、User、Resource）が Task を `waiting` にしたら、Pause と同じく新しい Node を起動せず、走っている Node を終わらせてから Run を終えます（`RunOutcome.WAITING`。Task は `waiting` のまま、Unblock した側が Enqueue します）。終わらせている間に Unblock されたら続けます。Planner の実行中も同じです。
- **Lease を失った Run と、Entry ごと Cancel された Task**: 削除する Project の Task の停止は Task と Entry を 1 つの Transaction で Cancel するので、Worker は Heartbeat で Lease の喪失として知ります。その DAG を走らせる者はもういないので、Task が `cancelled` なら DAG を Cancel します（自分の `epoch` で Fencing。別の Worker が引き継いでいれば拒否されます）。予期しない Error で Task を失敗にするときは、まず走っていた Node を `ready` に戻します。**戻せなければ Task を失敗にせず、Entry を Claim したまま残し**、Lease が切れた後の引き継ぎ（`acquire`）が戻します（失敗にすると、Restart は新しい DAG を使うため、古い試行が `running` のまま残るため）。Cancel された Task の DAG を閉じる処理は数回やり直します（失敗は Log だけ）。
- **Node の書き込みは Task の Run でも Fencing します**: `start_node` / `complete_node` / `fail_node` / `give_up_node` / `finalize` は、DAG の行の Lock の後に Task の行を `FOR SHARE` で読み、Task の `attempt` / `retry_count` が DAG を最後に引き継いだ Run と違うか、Task が終わっていれば（`completed` / `failed` / `cancelled`）`StaleRunError` で何も書きません。Epoch だけでは、Task が Fail・Retry（や Restart）された後、新しい Worker が DAG を引き継ぐ前に、古い Worker の結果が書かれて新しい Run に使われてしまうためです。Orchestrator はそれを受けたら書かずに次の `_watch` で Run を閉じます（`NodeWritesAreFencedByTheRunTest`）。
- **Runtime が報告する失敗の Class は閉じた一覧だけ**: `NodeOutcome.failed` の `error_class` は、`errors.RUNTIME_ERROR_CLASSES`（標準の例外の固定の名前と、Agent の Memory 不足を表す `AgentOutOfMemory`。Decision 0071、Approved）にあるときだけそのまま記録し、それ以外は `AdapterError` にします（Decision 0021 の 3: 固定の名前だけ、Adapter の独自の Class は `AdapterError`）。Orchestrator 自身の名前（`NodeTimeout` など）は Runtime には名乗らせません。OOM の失敗と Escalation は `agent_incidents` にも 1 行ずつ残り、System Health の `task_queue` が数えます（[System Health](#agent-の-oom-と-escalation)）。
- **一部の Repository だけを受け取った Node**: 親の Path Root と Host はそのままなので、除いた Repository は子の `TaskScope.excluded_repositories` に残し、その Worktree の Path と Remote の下の URL は範囲外（`OUT_OF_SCOPE`）にします（fail closed）。孫は親の除外を引き継ぎ、`scope_within` は除外を忘れた Scope を広すぎるとして拒否します。
- **Planner の Identity**: Planner の Runtime には Node の Key として `plan` を渡しますが、Sub-Agent の ID（`agent_id_of`）と Loop 検知の `step` には `@planner` を使います。Node の Key は英字で始まるので、Plan が `plan` という Node を持っても、Planner と ID や失敗の履歴を共有しません。
- **Cancel に応じない Runtime**: Timeout・Cancel・Budget の停止で Runtime の Coroutine を Cancel したら、その終わりを待つのは `CANCEL_GRACE_SECONDS`（10 秒。実時間）までです（Node の Task を束ねて待つ側はその 2 倍）。`CancelledError` を握りつぶす Runtime は**見捨て**（Log は件数だけ）、Node は通常どおり（`NodeTimeout` などで）失敗し、DAG の書き込みは `epoch` で Fencing され、Run は終わって Entry と Runtime の Timer も解放されます。見捨てた Coroutine はまだ動いているかもしれないので、試行ごとの `AttemptFence` を閉じ、その後の Tool 呼び出しと Budget の `charge` / `remaining` は `NodeStopped(ABANDONED)` になります（何も記録しません。`remaining` は `charge` と同じく、止まった Run でも `NodeStopped` です）。Orchestrator は試行を待ち終えたら、正常な終わりでも Fence を閉じます（`test_orchestrator_abandon.py`）。
- **Budget**: Node の起動ごとに `steps` を確認・記録し、再試行ごとに `retries` を記録します。Planner の呼び出しも同じで、どの呼び出しも `steps` を 1 つ、2 回目の呼び出しは `retries` も 1 つ使います（呼び出しの直前に予定の判定をし、使い切っていれば呼ばずに Decision 0007 の規則で止めます。再試行しない失敗は `retries` を使いません）。Node は `NodeBudgetHandle.charge(kind, amount)`（`tokens` と `gpu_seconds` だけ。`steps` / `retries` / `tool_calls` / `runtime_seconds` は Orchestrator・Broker・Timer が数えるもので、Node からは `InvalidQueueingArgumentError("kind")`）で報告し（**Run で Fencing**: `BudgetTracker.record(..., run=)` が Task の行を `FOR SHARE` で読み、同じ Transaction で現在の Run と終わっていないことを確かめてから記録します。Fail + Retry / Restart で置き換えられた Run や終わった Task の `charge` は何も記録せず `NodeStopped`（`SUPERSEDED` / `TASK_ENDED`）。**新しい仕事を始める書き込みは Task が `running` のときだけ**（`TaskNotRunningError`、同じ共有 Lock の下）: Node の試行の開始（`DagStore.start_node`）、Node の起動と Planner の呼び出しの `steps`（`record(..., require_running=True)`）、Run の Runtime の Timer（`start_runtime_in(..., run=)`）。`paused` / `waiting` の間も、走っている試行の結果（`complete_node` / `fail_node`、Node の `charge`、失敗の記録）は受け付けます（穏やかな停止）。**仕事の開始は 1 つの Transaction** です: Node の試行は `DagStore.start_node_in` と `BudgetTracker.record_in(STEPS)` を、Planner の呼び出しは `steps`（と `retries`）の `record_in` を、それぞれ 1 つの Transaction で行い（`Orchestrator._start_node` / `_start_planner_call`）、Commit の後にだけ Runtime を起動します。拒否された開始は何も課金せず、課金した Step には必ず開始があります。開始の Commit の後に PAUSE / WAIT が Commit した場合は穏やかな停止です。Planner は今の呼び出しを終え、その計画は保存します（`create(run=)` は「未終了」が条件で、`running` は要求しません）。計画は課金済みの呼び出しの結果で、保存しても何も始まらないからです（Node は再開まで始まりません）。捨てると、再開後に同じ呼び出しをもう一度課金することになります。Orchestrator 自身の `steps` / `retries` の記録、Loop 検知の失敗の記録（`LoopDetector.record_failure(..., run=)`）、計画の保存（`DagStore.create(..., run=)`）、Broker の `tool_calls` の記録（`TrackerBudgetProvider.charge(task_id, run, tool)`: 実行中に Run が置き換えられた・Task が終わった呼び出しは記録せず Log だけ。Audit には実行として残る。Issue #126、Decision 0046）も同じ Fencing です）、Budget が尽きた Node と、同じ Run の他の Node は `NodeStopped` で止まります。Tool 呼び出しは Broker の `BudgetProvider`（`TrackerBudgetProvider`）が `tool_calls` として原子的に記録します。Budget を使い切った時の遷移は Decision 0007 のとおりです（`retries` は `failed`、それ以外は `waiting`）。`BudgetPreset` の設定は `Orchestrator.enqueue_task(task_id, preset=...)`（Preset のない Task は `budget_not_configured` として `failed` にし、Timer を開始しません）。

### DAG の永続化と Fencing

| Table | 内容 |
| --- | --- |
| `agent_dags` | Task の**試行ごと**に 1 つ（`UNIQUE (task_id, attempt)`）。`state`（`active` / `succeeded` / `failed` / `cancelled`）、`epoch`（Fencing Token）、`owner`、`task_retry_count`（Retry の検出）、`plan_bytes`（受け入れた Plan の UTF-8 の大きさ。行をまたぐ合計は CHECK で測れないため、Service が宣言し DB が範囲を強制する。変更不可） |
| `agent_dag_nodes` | Node（`ordinal`、Role、`goal`、`input`、`required`、Plan が求めた Capability / Repository、`state`、Ladder の段 `agent_index`、`approach`、`attempt_count`、`rung_attempts`、`result`、`error_class`）。結果は JSONB（64 KiB の CHECK）。Revision `0282` から、受け入れた Plan が割り当てた Agent `assigned_agent`（Decision 0099 の 4。NULL は `0282` の前に作った Node で、Ladder の 1 段目から） |
| `agent_dag_edges` | `node_key` が `depends_on_key` に依存（追加のみ） |
| `agent_dag_node_attempts` | Node の起動ごとの記録（Agent の段、`approach`、起動した `epoch`、`running` / `succeeded` / `failed` / `interrupted`、失敗の Class と Signature）。Revision `0133` から、実際に走らせた場所と Agent・Model（`placement`、`placement_agent`、`placement_model`、`placed_at`）と、Cloud のときの内容の SHA-256・大きさ・`audit_events` の行の ID（上の「Placement」） |
| `agent_plan_calls` | Planner の呼び出しごとの記録（Revision `0281`、Decision 0099 の 3）。Task・Run（`task_attempt`・`retry_count`）・Run の中の通し番号 `seq`（DB が振る）・Claim の中の番号 `claim_call`（Ladder の段）・呼び出した Worker の `owner` と、`agent_dag_node_attempts` と同じ Placement の 7 列。`UNIQUE (task_id, task_attempt, retry_count, seq)`。下の「Planner の呼び出しの記録」 |

- **Fencing**: Worker が DAG を引き継ぐ（`acquire`）たびに `epoch` を 1 増やし、書き込みは全て自分の `epoch` を示します。書き込みは DAG の行を `SELECT ... FOR NO KEY UPDATE` で Lock してから `epoch` を比べ、引き継ぎと同じ Lock を取るため、**引き継ぎの後の書き込みも、引き継ぎを Lock 待ちしていた書き込みも、古い `epoch` なら何も変えずに `StaleDagEpochError`** になります。**引き継ぎは Queue の Lease の証明と 1 つの Transaction** です（`Orchestrator._acquire_dag`: `DagStore.acquire_in` が DAG の行を Lock し、`TaskQueue.heartbeat_in` が Entry の行を Commit まで Lock して Lease を判定・延長。Lock の順は DAG → Entry）。計画に時間がかかる間に Lease を失い、別の Worker が Entry を Claim して DAG を引き継いでいても、古い Worker の引き継ぎは `LeaseLostError` で Rollback され、`epoch` を上げて正当な Worker を Fencing することはありません（`test_a_stale_planner_cannot_take_the_dag_from_its_replacement`）。同じ Lock が 1 つの DAG の書き込みを直列にするので、同時に終わった 2 つの Node の合流点は必ず `ready` になります。Node の試行も Fencing します（`attempt_count` を示さない報告は `StaleNodeAttemptError`）。
- **Worker が死んだ場合（Crash）**: 次の Lease 保持者が Task を引き継ぎ（Task が `running` のまま）、`acquire` が走っていた Node を `ready` に戻し試行を `interrupted` にします。中断された試行も、その段の試行数に数えます。死んだ Worker が戻って報告しても、Queue（`LeaseLostError`）、Runtime の Timer（`StaleRuntimeSessionError`）、DAG（`StaleDagEpochError`）のどれでも拒否されます（`test_a_crash_mid_node_is_recovered_and_the_zombie_is_refused`）。
- **Retry / Restart**: Retry（同じ試行の新しい Run）は `acquire` が失敗・Blocked の Node を開き直して続きから実行します。Restart は新しい試行なので新しい DAG です（古い DAG は履歴）。**すでに `succeeded` の DAG は開き直しません**: Evaluator が Task を `failed` にして Retry された場合、Orchestrator は同じ DAG の結果をそのまま使って Task を `evaluating` へ戻します（Node は再実行せず、Budget も使いません。1 試行に 1 つの DAG で、結果は確定しているためです。仕事をやり直したいときは Restart です。Decision 0021 の 6）。このとき Budget の確認も Runtime の Timer も行いません（何も走らないので、使い切った Budget が評価への引き渡しを止めることはありません）。同じ Run のまま DAG だけが閉じていた場合（DAG を閉じた後、Task の Command の前に Worker が死んだ）も、DAG の結果のとおりに Task を進めます（`succeeded` は `evaluating` へ、`failed` は `failed` へ）。
- **Application の Role の権限**（Role を分ける構成、`PAW_APP_DATABASE_ROLE`）: Migration `0034` は 4 つの Table のそれぞれに [`grant_app_privileges`](#migration-は-application-の-role-に権限を与えるcontributor-向けの規則) で必要な最小の権限だけを与えます。DELETE と TRUNCATE はどこにも与えません。

  | Table | Application の Role の権限 |
  | --- | --- |
  | `agent_dags` | SELECT、INSERT、UPDATE は `state`、`epoch`、`owner`、`task_retry_count`、`updated_at` だけ（`task_id`、`attempt`、`node_count`、`plan_bytes` は変えられない。`FOR NO KEY UPDATE` の Lock に UPDATE 権限が要る） |
  | `agent_dag_nodes` | SELECT、INSERT、UPDATE は `state`、`agent_index`、`approach`、`attempt_count`、`rung_attempts`、`result`、`error_class`、`finished_at`、`updated_at` だけ（Plan が言ったこと `key`、`ordinal`、`role`、`goal`、`input`、`required`、要求は変えられない） |
  | `agent_dag_edges` | SELECT、INSERT だけ |
  | `agent_dag_node_attempts` | SELECT、INSERT、UPDATE は `state`、`error_class`、`failure_signature`、`finished_at` と、Migration `0133` の Placement の 7 列（`placement`、`placement_agent`、`placement_model`、`placed_at`、`content_fingerprint`、`content_bytes`、`placement_audit_id`。一度書いたら Trigger が変更を拒否する）だけ |
  | `agent_plan_calls`（Migration `0281`） | SELECT、INSERT、UPDATE は Placement の 7 列だけ（一度書いたら Trigger が変更を拒否する。`owner`・`seq`・Run は変えられない。DELETE なし） |

  `agent_dag_nodes.assigned_agent`（Migration `0282`）は Node と一緒に INSERT で書き、UPDATE はできません（割り当ては受け入れの後に変わらない）。

- **Plan の `agent` と始まりの段（Issue #297、[Decision 0099](../../docs/decisions/0099-claude-planner-and-node-assignment.md) の 4、Migration `0282`）**: Plan の Node は任意の Field `agent`（Agent の Label の形 `[a-z][a-z0-9._-]{0,63}`）で、始める Agent を **提案** できます。`OrchestratorConfig.assignment`（`runtime.toml` の `[orchestrator.assignment]`。Role ごとの `allowed` と `default`。`allowed` は Role の Ladder の中でなければ組み立てで拒否）に対して `OrchestratorConfig.assign` が検査し、Role が許さない Agent（未知の Label、Worker に `claude` / `codex`、Planner の Role に `codex` など）の Plan は **全体を** `InvalidPlanError`（`agent_not_allowed`）で拒否します（既定に黙って直さない。Planner の失敗の 1 回として、次の Planner へ）。`agent` のない Node には Role の既定（Reviewer のように既定のない Role は、Ladder の中で `allowed` にある最初の段）を入れ、すべての Node の割り当てを `agent_dag_nodes.assigned_agent` に明示して保存します（大きさの上限には入れた `agent` も数える）。`[orchestrator.assignment]` がなければ、どの Role も Ladder の 1 段目だけを許し、それが既定です（今までの動き）。Node の最初の試行は割り当てた Agent の段（`agent_index` は Ladder の絶対の位置）で始まり、Escalation は今の規則で上の段へ移ります。`assigned_agent` が NULL の Node（`0282` の前に作った DAG。Retry で開き直したものも）は今までどおり 1 段目から走ります。設定の変更で割り当てた Agent が Ladder から消えた、または Ladder の中で動いた（Escalation の前の Node は今の段がその Agent でない、Escalation の後の Node はその Agent が今の段より上）Node は、別の Agent で走らせず `AssignmentUnavailable`（Orchestrator の名前。Runtime は名乗れない）で、Retry せずに失敗します。Planner には Role ごとの候補と既定を `NodeAssignment.agent_choices` で渡し、Planner の Prompt（`agents/local.py` の `agent_choices_text`。Local と CLI の Runtime が使う `node_prompts` で同じ文）と `submit_plan` の Tool の説明に書きます。CLI の段の有効化（Decision 0099 の 6）は後の PR です。

- **Planner の呼び出しの記録（Issue #297、[Decision 0099](../../docs/decisions/0099-claude-planner-and-node-assignment.md) の 3、Migration `0281`）**: Planner の呼び出しには DAG も試行の行もないので、`agent_plan_calls` に記録します。行は `_start_planner_call` の Transaction（Task がこの Run で `running`・Step の計上・`TaskQueue.heartbeat_in` で Queue の Lease の証明）で作り、`seq` はその Run の最大 + 1 です（Entry の Lock の下で読むので、Retry の Run も、同じ Run で Lease を引き継いだ Worker の呼び出しも、前の行とぶつからない）。Ladder の段は今までどおり Claim ごとの `claim_call` で決めます。呼び出しの `NodeAssignment.placement` は `PlanCallPlacementHandle` で、その `record` は 1 つの Transaction で (1) Task がこの Run で `running`（行を共有 Lock）、(2) この Worker がまだ Lease を持つ（`heartbeat_in`）、(3) 行の `owner` がこの Worker で、その Run の最大の `seq` がこの行、を確かめてから Placement の列と、Cloud なら `audit_events` の行（`orchestrator.cloud_send`、`reason` `cloud_planning`、`agent_id` は Planner の呼び出しの Agent の ID）を書きます。どれかが合わなければ何も書かず `NodeStopped` で、`CloudGate` は送りません。Placement の前に Run が替わった・Lease を失った呼び出しの行は、Placement の列がすべて NULL のまま残ります（始めたが送らなかった呼び出し）。内容の指紋は Orchestrator が Planner に渡した Task の `title` と `input` から計算します。Local の Planner の呼び出しも同じ行に記録します（`HybridRuntime` が `local_gpu` / `local_cpu` を書く）。Planner の呼び出しには、接続の Service があれば Node と同じ `NodeConnectionGateway`（`execute_session` だけ）を渡します。Cloud のときは、Fencing の確認の後・書く前に、同じ Transaction で `DagStore` の `cloud_send_check`（`ConfiguredCloudPolicy.recheck_in`: 単一 User の Lock の下で有効な User を数え直す。Decision 0099 の 2 の 3）を Node の試行と同じく尋ね（Orchestrator が DAG の Store の Check を渡す）、`True` でなければ何も書かず `CloudSendRefusedError`（`CloudGate` は `CLOUD_POLICY_DENIED`）です。Claude Code の CLI の Runtime（`ClaudeCliRuntime`）は Planner の Role を受け（Decision 0099 の 3）、Node と同じく `CloudGate` を通して送ります（Tool は読み取りだけの `bash` と `submit_plan`。`placement` か `connections` のない呼び出しは Gate が断る）。Codex の CLI は今までどおり Planner を断ります。CLI の段は組み立てでまだ無効（Decision 0099 の「PR の分け方」6）なので、今は Planner は Cloud へ送られません。
- **独立した Review（Issue #297、[Decision 0099](../../docs/decisions/0099-claude-planner-and-node-assignment.md) の 5、`orchestrator/reviews.py`）**: 書き込む Task（`read_only` でない）の Plan に Worker の Node が 1 つ以上あれば、Backend は受け入れた Plan に 2 つの Reviewer の Node を足します: `paw-review-claude`（`agent` `claude`）と `paw-review-codex`（`agent` `codex`）。どちらも `required`、すべての Worker の Node に依存し、互いには依存しません（並列）。`title` は固定（`Independent review by Claude` / `... by Codex`）、`goal` は固定の文に Task の `title`（1 行にし、200 文字まで）と Worker の Node の Key を入れたものです。`paw-` で始まる Key は Backend のもので、Planner の Plan にあれば `InvalidPlanError`（`reserved_key`。Planner の失敗の 1 回）です。Node の数（32）・依存の数（1 Node に 8）・深さ・大きさは足した後の Plan で確かめ、超えれば同じく拒否します（Planner の Prompt に「30 Node・8 Worker まで」と書く）。読み取りだけの Task には足しません。足すのは Reviewer の `allowed` が `claude` と `codex` の両方を含むとき（`OrchestratorConfig.adds_required_reviews`。`[orchestrator.assignment]` を書けば `runtime.toml` の検査がそれを求める）だけで、CLI の段が無効な今の配備では足しません（走れない Review で書き込む Task がすべて失敗しないように）。**独立の規則**: この 2 つの Node は、もう一方の Review の Agent と、上流の Worker の試行を実際に走らせた Agent（`agent_dag_node_attempts.placement_agent`。失敗した試行も数える）の段では走らず、Escalation でもその段を飛ばします（上に段がなければ Escalation しない。今の Ladder `["claude", "codex"]` ではどちらも Escalation しない）。今の段がその Agent なら（Worker が `codex` に Escalation して走ったときの Codex の Review）、その Node は Runtime を呼ばずに `ReviewNotIndependent`（Orchestrator の名前）で Retry せずに失敗し、必須なので DAG と Task は `failed` で Human が判断します（Claude の Review は走る）。**Reviewer の読み取り専用の Worktree**: Worker の Node に依存する Reviewer の Node（Backend の 2 つも、Planner の Reviewer も）には、`NodeWorkspaces.prepare_review`（任意の口。`GitWorktreeCoordinator` が実装）が Reviewer 自身の Branch `paw/<task>/<attempt>/<node>` の Worktree を用意します: Integration の Branch から作り、上流の Worker の Branch を Merge する **前** に `refs/paw/review-base/<branch>` を一度だけ書き（動かさない）、それから Worker と同じ手順で上流の Branch を Merge します（衝突は `WorktreeConflict`）。Ref を書く前に落ちた Branch は、First-parent の履歴を上から辿って上流の Worker の Merge を飛ばし、最初の Integration の Branch にある Commit を起点に戻します（それ以外の Commit があれば推測せず `WorktreeUnavailable`）。`NodeWorktree.read_only` の Worktree は Reviewer だけが持て（それ以外の Role、または Reviewer の書ける Worktree は `ScopeEscalation`）、Toolkit は書き込みの Tool を出さず、Sandbox は読み取り専用で Mount し（書き込む呼び出しは `read_only_worktree` で拒否）、`repo.git.changes` / `commit` も拒否します。Reviewer の Prompt に `git log -p refs/paw/review-base/<branch>..HEAD` を書き、Git の Shim は Review の Worktree に限ってこの起点から `HEAD` までの `diff` / `log -p` / `show` を許します（`gitread.py` は `refs/paw/base/<branch>` のない Branch に限って `refs/paw/review-base/<branch>` を尋ね、それを起点にする。Worker の読み取りは今までと同じ呼び出しだけ。除外 Path と保護された File は今までどおり Mask と Pathspec で外す）。Review の Branch は Integration しません。SSH の Wrapper は `update-ref refs/paw/review-base/paw/<b>`・`rev-parse --verify --quiet refs/paw/review-base/paw/<b>^{commit}`・`log --first-parent --max-count=<n> --format=%H %P refs/heads/paw/<b>` を足して受け付けます（`deploy/ssh-git-wrapper`）。Review の指摘の中身を Merge Ready の判定に使う規則は Decision 0099 の「未決」です。

  `tests/test_orchestrator_grants.py` が、Migration を実際にこの構成で実行し、Superuser でない Role で DAG Store・Orchestrator・Planner・Budget・制御・Lease・Tool の Test を全て実行します。あわせて、この表と Role の権限が一致すること、Plan や履歴の書き換え、削除、Schema の変更が拒否されることを確認します。

### Project 削除の Sweep（`ProjectTaskStopLoop`）

Decision 0008 の 8 が Orchestrator に課した「削除待ちの Project にも通常の周期で `stop_project_tasks` を呼ぶ」の実装です。Application の Lifespan が、DB があり `PAW_PROJECT_TASK_STOP_INTERVAL_SECONDS`（既定 60、0 で停止、10〜3,600）が 0 でないとき起動し、終了時に `stop()` と Cancel で止めます（DB を破棄する前）。同じ場所で、放置された接続の呼び出しの Reaper（`PAW_CONNECTION_REAP_INTERVAL_SECONDS`、既定 600、0 で停止、60〜86,400）も起動・停止します（「共有接続」の節）。

- **1 周期**: 未処理の要求（`pending_project_ids`）の Project を先に、次に**削除待ちの全 Project**（要求が処理済みでも。処理の後で作られた Task と Entry を止めるため）を id の順に、前の周期の続きから（Cursor）最大 50 件（`projects_per_cycle`）。1 Project に 1 周期で最大 5 回（`rounds_per_project`）呼び、`done` にならなければ次の周期が続けます。
- **周期**: 最初の周期は起動の 5 秒後、以降は周期ごと（未完了があれば 5 秒後）。周期全体が失敗したら 10 秒から倍で、周期を上限に待ちます。1 つの Project の失敗は他を止めません（Log は Exception の型名だけ）。
- 削除待ちの一覧は、状態を Statement に書き込んだ（`literal_execute`）部分 Index `ix_projects_pending_deletion` の Query です（Plan の Test つき）。停止は Application の `TaskService`（下の「本番の組み立て」。Listener は Task 終了の後処理）で行うので、止めた Task の承認も取り消され、Task から来た `session_only` の Memory も退役します（`tasks=` を渡さずに作った Loop は、従来どおり `revoke_on_task_end` だけの `TaskService` を自分で作ります）。

### 組み立て

```python
gate = ProjectStateGate()  # Issue #83（Decision 0020）: TaskService と TaskQueue に必須
approvals = ApprovalService(PostgresApprovalStore(database), audit_sink)
tasks = TaskService(
    database, project_gate=gate, listeners=[approvals.revoke_on_task_end]
)
budget = BudgetTracker(database)
queue = TaskQueue(database, project_gate=gate)
broker = ToolBroker(
    registry,
    authorizer,
    PostgresApprovalStore(database),
    audit_sink,
    budget=TrackerBudgetProvider(budget),
    task_activity=PostgresTaskActivity(database),
    # Issue #126: 全ての呼び出しで Worker の Lease を確かめる
    lease=QueueLeaseVerifier(queue),
)
orchestrator = Orchestrator(
    tasks=tasks,
    queue=queue,
    budget=budget,
    loops=LoopDetector(database),
    store=DagStore(database),
    activity=PostgresTaskActivity(database),
    tools=ToolRunner(broker, executor),
    authority=authority,  # TaskAuthority: 親の Grant と、呼び出しごとに現在の Scope（Working Set）
    runtimes={"local": local_runtime, "codex": codex_runtime},
    config=OrchestratorConfig.uniform(["local", "codex"]),
)
await orchestrator.enqueue_task(task_id, preset=BudgetPreset.STANDARD)
await orchestrator.serve("worker-1", stop_event)  # または run_once("worker-1")
```

**Project state Gate（Issue #83、Decision 0020）は明示的に渡します。** `TaskService` と `TaskQueue` は `project_gate` を必須の keyword にし、`None` を拒否するため、省略に頼る組み立ては起動時に `TypeError`（Queue は `InvalidQueueingArgumentError`）になります。この 2 つを作る Production の場所は、`create_app` が呼ぶ `build_task_execution`（Gate の既定は `ProjectStateGate()`。下の「本番の組み立て」）と、Application の Lifespan が起動する `build_project_stop_loop(database, project_gate=...)` です。Lifespan は `ProjectStateGate()`（`paw_backend.projects`）と Application の `TaskService` を渡し、Loop は自分の `TaskQueue` を Gate つきで作ります（`project_gate` は既定値のない引数）。Gate を持たない Test（Project を作らない Test）は `tests/gate_support.py` の `ALWAYS_ACTIVE`（何でも Active とする名前つきの Gate）を毎回明示して渡します（`Harness` の `project_gate=` の既定値もそれです）。Production の Code はその名前を持ちません（#83 の Test が確かめます）。`test_orchestrator_wiring.py` が Gate の受け渡しと拒否を、`test_orchestrator_project_sweep_app.py` が Lifespan が実際の `ProjectStateGate` を渡すことを確かめます。

**Project が Active でないときの Orchestrator（Decision 0020）**: `TaskQueue.claim_next` は Active でない Project の Entry を Claim せず（Entry は `queued` のまま、Unarchive の後に Claim されます）、Start は Gate を通ります。Claim の後に Project が Archive / 削除の開始になり、Gate が Start を拒否した（`ProjectNotActiveError`、または Lock を時間内に取れない `ProjectBusyError`）ときは、Entry を Queue へ**戻し**（`release`。順番と世代は保たれます）、Task は `queued` のままで、Runtime の Timer・Node・Budget・DAG の `epoch` のどれにも触れません（`RunOutcome.SKIPPED`。Project が Active になれば次の Claim が実行します）。すでに**走っている** Task は止めません（`begin_evaluation`・`fail`・`wait` は Gate を通りません）。走っている Task の Worker が死んで Project が Archived のままなら、その Entry は Lease が切れても Claim されず、Unarchive の後に次の Worker が引き継ぎます（Start しないので Gate は通りません）。`enqueue_task` は Active でない Project の Task を `ProjectNotActiveError` で拒否します（`test_orchestrator_project_gate.py`）。

これは Decision 0006 の「後続の課題」（`TaskService` への `revoke_on_task_end` の配線と `PostgresTaskActivity` の注入は PAW-034）の実装の形です。Application の Process が Agent の Runtime へ DB 接続を渡さないこと（Decision 0006 の前提）は、この組み立てを行う側の責務です。

### 本番の組み立て（Composition Root、Issue #125）

**[Decision 0047（Approved）](../../docs/decisions/0047-task-execution-composition-and-task-end-effects.md)** の推奨どおりに実装しました。

`create_app` は DB が設定されているとき `build_task_execution`（`orchestrator/composition.py`）で次を 1 回だけ組み立て、`app.state.task_execution`（`TaskExecution`）に置きます。DB がなければ `None` です。

| 部品 | 組み立て |
| --- | --- |
| `TaskService` | `ProjectStateGate()`、Listener は `TaskEndCleanup.on_task_event` の 1 つ（承認の取り消しを含む） |
| `StoredTaskAuthority`（`orchestrator/authority.py`） | 本番の `TaskAuthority`。呼び出しごとに Working Set を `TaskService.restore` で読み直し、`RepositoryService.working_set_acl` / `scope_entries` で各 Repository を解決する（下） |
| Tool Broker と `ToolRunner` | Application の Authorizer、`TrackerBudgetProvider`、`PostgresTaskActivity`、`RepositoryService`（`registrations`）、`TaskService`（`use_gate`）。Registry は Working Set の Tool だけ（`WorkingSetExecutor`）。組み立ては `build_tool_broker` の 1 か所 |
| `Orchestrator` | `create_app(agent_runtimes=..., orchestrator_config=...)` を渡したときだけ（Backend に本番の `AgentRuntime` はまだない）。Worker（`serve`）は起動しない |
| `GitWorktreeCoordinator`（`TaskExecution.worktrees`） | `Orchestrator` を組み立てるときだけ、その `worktrees=` に渡す（Issue #155。下の「[Parallel Worktree / Integration Node](#parallel-worktree--integration-node)」）。git は `create_app(git_runner=...)` / `build_task_execution(git_runner=...)` の配備の `GitRunner`（既定 `SubprocessGitRunner()`）で、Task の作成者の Linux Account（`LoginNameAccountDirectory`）として動く。置き場所・Timeout・最小 uid は `RepositoryPolicy.from_settings`。無効にする設定はない（[Decision 0056（Approved）](../../docs/decisions/0056-production-worktree-wiring.md)） |
| 定期の Loop | `build_freshness_loop`（下）。Lifespan が起動・停止する |

**本番の `TaskAuthority` の Scope**: 保存された Working Set の役割（`with_working_set_roles`）、Scope に入った Checkout の Root（`target` が先）、それらの Remote の Host、Task と各 Repository の Project の現在の状態（Deleted は除く）。登録がない・委任した User の `ready` の Checkout がない Repository は Scope から外し、Root が変わった Checkout は呼び出しを失敗させます（Fail closed）。`scope_entries` が返す他の Checkout（Worktree を囲む・中にある）は、Scope に入っていなければ `excluded_repositories` です。`credential_handles` は空です（Credential を Task に結び付ける仕組みがまだないため）。親の Grant は Node の Role の上限の和（`project.read`、`project.task.run`、`project.repo.write`）で、Task の Run から導いた Agent の id、Scope の Project です。

**Task の終了（`orchestrator/task_end.py`）**: 終了状態（`completed` / `failed` / `cancelled`）への遷移の Commit の直後に、Listener が承認を取り消し（`ApprovalService.revoke_task`）、Task から来た `session_only` の Memory を退役させます（`FreshnessMaintenance.end_task` を、Batch に満たなくなるまで最大 20 回・最長 10 秒。承認の取り消しは自分の Deadline を持つ）。片方が失敗しても、もう片方は行います（失敗は型名だけを Log）。終了状態**から**の遷移（Retry / Restart）では承認だけを取り消します。後処理は遷移の Transaction の外なので、途中で失敗したもの・Process が落ちて走らなかったもの・`SKIP LOCKED` で飛ばされたものが残ります。**再実行できる後処理**（`TaskEndResidue` と `TaskEndCleanup.sweep`）は、保存された状態から「開いた承認」か「`active` の `session_only` の Version の `task` Source」を持つ終了状態の Task を探し（1 回に最大 100。前の Sweep が取った最後の Task の次から id 順に続け、100 に満たなければ次は先頭から。後処理が失敗し続ける Task が先頭にあっても、後ろの Task が再試行されないことはありません）、同じ後処理を行います。印は記録せず、残っているもの自体が記録です。どちらも冪等です。**再開した後にまだ動いていない Task**（最新の遷移が終了状態からの Retry / Restart で、Start などの遷移がまだない）も、終わった Run の後処理の対象です（[Decision 0064](../../docs/decisions/0064-reopened-task-session-only-memories.md)）。その間の Task の `session_only` と開いた承認はすべて終わった Run のもので、Fence（`finish()`）と Sweep の Query はこの Task も「終わった」と数えます。Retry が Fence より先に Task の行を取っても、終わった Run の Memory は退役されます。

**Orchestrator の Worker（[Decision 0086](../../docs/decisions/0086-orchestrator-worker-start.md)、Proposed）**: `create_app` が Orchestrator を組み立てたとき（Agent の Runtime か Local の Runtime と `orchestrator_config`）だけ、Lifespan が `PAW_ORCHESTRATOR_WORKERS`（既定 1、0 で止める、最大 8）個の `Orchestrator.serve` を動かします。Worker の ID は `<host>:<pid>:<n>`。終了時は最初に Worker を取り消します（持っている Entry を返し、走っていた Node は `ready` に戻る。取り消しの後の待ちは `PAW_SHUTDOWN_TIMEOUT_SECONDS` まで）。Orchestrator を組み立てない配備（今の本番）では何も起動しません。

**定期実行（`orchestrator/freshness_loop.py`）**: `FreshnessJobLoop` が 1 周期に、Task 終了の Sweep、`mark_revalidation_due`、`expire_due` の順に走らせます（各 Job は Batch いっぱいを変えた間だけ繰り返し、最大 20 回。Task 終了の Sweep も 100 件を取った間は、前の続きから繰り返す。1 つの段の失敗は他を止めない）。間隔は `PAW_FRESHNESS_JOB_INTERVAL_SECONDS`（既定 3,600、0 で停止、60〜86,400）で、最初の周期は起動の 60 秒後（間隔がそれより短ければ間隔）。`end_session`（Session の終了の記録がまだない）と、Event に応じて呼ぶ `mark_triggered`・`mark_repo_head` は含みません。

Test: `test_orchestrator_authority.py`（本番の `TaskAuthority`。最後の Test は Orchestrator と実際の Broker を通す）、`test_orchestrator_task_end.py`（終了の後処理と Sweep、実際の Job の周期）、`test_orchestrator_freshness_loop.py`（Loop・設定・Lifespan）、`test_orchestrator_composition.py`（組み立て）。

### 制限と未確認の点

- Agent の Runtime、実 Model、実際の Tool の Executor はありません（Fake で Test）。Runtime が `NodeStopped` を通す契約と、Executor の契約（Tool Broker の節）は実装側の責務です。
- 承認待ち（`NEEDS_APPROVAL`）で Task を `waiting`（`approval`）にする配線はありません（承認の Endpoint が PAW-022 以降）。Runtime は `NEEDS_APPROVAL` の結果を受け取り、承認後に `approval_id` を付けて呼び直します。
- Node の停止は、Cancel と Stop Now を区別しません（どちらも Node を即座に止めます。成果物は Worktree に残ります）。
- Evaluator の実体による完了、Resource Scheduler による並列数（PAW-036 の `HybridRuntime` を Runtime として渡すと、同時に走る Local の Node の数が KV Cache で決まります。[GPU / Compute Resource Scheduler](#gpu--compute-resource-scheduler)）、Working Set の永続化（#85）、Node ごとの予算は含みません。Worktree の作成・統合（PAW-035）は、`Orchestrator(worktrees=...)` に渡す `NodeWorkspaces`（次の節）が行います。渡さなければ PAW-034 のとおり動きます。本番の組み立て（`build_task_execution`）は、Orchestrator を組み立てるときに必ず `GitWorktreeCoordinator` を渡します（Issue #155）。
- **実 PostgreSQL 18 で Test しました。** 複数の Process が同じ DAG を触る競合（Lock の順序）は、別の接続 Pool（別の Worker Process の代わり）を使った Test で確かめています。
- 削除待ちの Project の Sweep は、Task Lane / Queue Lane の Gate（Issue #83）の実装ではありません。競合そのものは閉じず、周期の再実行で止めます。
- `TaskQueue` の Lease は Database の時計で判定され、Worker の Heartbeat の間隔（既定は Lease の 1/4。`Orchestrator` は、3 回続けて失敗する Heartbeat が Lease の切れる前に終わらない間隔（`heartbeat_seconds × 3 ≥ lease_seconds`）を作成時に拒否します）の間は、Lease を失った Worker が気づかず Node の Runtime を動かし続けることがあります（書き込みは `epoch` が拒否し、Tool の呼び出しは Broker が Lease で拒否します: Issue #126）。Broker の Lease の確認は判定の時点の読み取りで、**確認の後に実行中の呼び出しの間に Lease が切れても、その呼び出しは止めません**（Executor の副作用は Fencing できません。Heartbeat が Lease を失うと Node を Cancel します）。Runtime の副作用（File への書き込み）は At-least-once で、Node の冪等性は Runtime の責務です。

### Test

`apps/backend/tests/test_orchestrator_*.py`、`orchestrator_support.py`、`test_authz_delegation.py`。標準 `unittest` だけで、`test_orchestrator_plan.py`（Plan の検査の表と、ランダムな DAG の位相順・Cycle 検出）、`test_orchestrator_assignment.py` の前半（Plan の `agent`・`OrchestratorConfig.assign`・Planner の Prompt）、`test_orchestrator_result.py`、`test_orchestrator_scheduling.py`（純粋な規則と、ランダムな DAG の Property Test）、`test_orchestrator_scope.py`、`test_orchestrator_argument_validation.py`（全 Public Method × 全引数 × 誤った値の表。DB を設定しない Database を渡し、DB に届く前に型付きのエラーになること）、`test_orchestrator_migration.py` の前半と `test_orchestrator_project_sweep.py` の前半は DB を使いません。
それ以外は実 PostgreSQL（`PAW_TEST_DATABASE_URL`）を使い、未設定なら Skip します: 永続化と Fencing の競合（`test_orchestrator_store.py`: 引き継ぎ・書き込み・Lock 待ちの順序、同時に終わる 2 Node、同じ Node の 2 重の起動）、実行・並列・結果の受け渡し（`test_orchestrator_run.py`）、失敗・Retry・Escalation・Isolation（`test_orchestrator_failures.py`）、Plan の受け入れ（`test_orchestrator_planning.py`）、Budget（`test_orchestrator_budget.py`）、Pause / Cancel / Retry / Restart（`test_orchestrator_control.py`）、Lease・Crash・引き継ぎ（`test_orchestrator_lease.py`）、Tool 呼び出しの Lease の Fencing と `tool_calls` の Run への計上（`test_orchestrator_lease_fencing.py`。Issue #126）、終了の Command と Start の Fencing（`test_orchestrator_fenced_commands.py`: Barrier で「最後の確認の後、Command の前」に `fail` → Retry → Start を割り込ませる）、`succeeded` の DAG の Retry と予期しない Error の後始末（`test_orchestrator_recovery.py`）、走っている間の Runtime の Budget（`test_orchestrator_runtime_budget.py`）、Gate の明示的な組み立て（`test_orchestrator_wiring.py`）、Project が Active でないときの Claim・Start・走行中の Task（実際の `ProjectStateGate`。`test_orchestrator_project_gate.py`）、Worker の停止と `serve`（`test_orchestrator_shutdown.py`）、実際の Tool Broker と（`test_orchestrator_tools.py`）、ランダムな DAG を Orchestrator 全体で動かす Property Test（`test_orchestrator_property.py`）、Migration の上げ下げと Model との一致（`test_orchestrator_migration.py`、Revision `0133` は `test_orchestrator_placement_migration.py`）、Placement の記録と Cloud の外部送信の Audit（`test_orchestrator_placement.py`: Fencing・1 回だけ・Audit の行と同じ Transaction・DB の CHECK と Trigger・`HybridRuntime` を Orchestrator に入れた Local / Cloud）、Plan の `agent` と始まりの段（`test_orchestrator_assignment.py`: 割り当ての保存と始まりの段・候補の外の Plan が Planner の失敗になること・Escalation・NULL の古い Node と その Retry・`AssignmentUnavailable`、Migration `0282` は `test_dag_node_assignment_migration.py`）、独立した Review（`test_orchestrator_reviews.py`: 書き込む Task に 2 つの Node が足され読み取りだけの Task には足されない・`reserved_key`・足した後の上限・Claude の Review が `codex` へ Escalation しない・Worker が `codex` で走ったら Codex の Review が `ReviewNotIndependent`・Prompt Injection の回帰。Reviewer の読み取り専用の Worktree は実 git で `test_worktrees_review.py`、Shim の範囲は `test_sandbox_gitread.py`）、Planner の呼び出しの記録（`test_orchestrator_plan_calls.py`: Retry の Run と Lease の引き継ぎで `seq` がぶつからないこと・Lease を失った古い Worker の記録が拒まれ何も送らないこと・NULL の行が残ること・記録と Audit が同じ Transaction・送る前に記録があること・`CloudGate` が記録の拒否で送らないこと・確かめ直しの Hook、Migration `0281` は `test_plan_calls_migration.py`）、Sweep（`test_orchestrator_project_sweep.py`）、非 Superuser の Role（`test_orchestrator_grants.py`）。時間は注入した `ManualClock` で、速度に依存する Test はありません（Lock 待ちや非同期の進行は上限を長く取った待機で確かめます）。

## Agent Runtime の共有部品（Issue #208、Decision 0083、Approved）

`paw_backend/agents/` は Orchestrator の実 Runtime（Local の Main Model の Tool loop、Codex / Claude Code の CLI）とその共有部品の Package です。Decision 0083 の 11 の段階ごとに入り、いまは段階 1（共有部品）と段階 2（[Tool Broker のファイル・Shell・Git の Tool と Sandbox](#tool-broker-のファイルshellgit-の-tool-と-sandboxissue-208decision-0083-の段階-2)、`paw_backend/sandbox/`）です。Runtime と CLI はまだ何も動かしません。

| File | 内容 |
| --- | --- |
| `failures.py` | 閉じた失敗の対応表（`ErrorClassifier`、Decision 0083 の 4）。`Failure`（理由ごとの固定の文）→ `error_class`（すべて `RUNTIME_ERROR_CLASSES` の名前）と `escalate`。`retryable=False` の行はありません。Cloud の振り替えの経路（`fallback=True`）の Gate の拒否だけは `HybridRuntime` の `ComputeUnavailable`。`from_error` は `NodeStopped`・Cancel・`MemoryError` を握りつぶさずに上げ、他の例外の文は読みません |
| `reasoning.py` | Reasoning の履歴の方針の差し込み口 `ReasoningHistoryPolicy.prepare(messages, prompt_tokens=...) -> messages`（Decision 0083 の 3）。Runtime は返った Message を送り、以後はそれを履歴として持ちます（外した Reasoning は元に戻りません）。方針は 2 つ: **Main（Qwen3.8-27B-FP8）の既定の `DropOlderReasoning(keep_last=2, min_prompt_tokens=32_768)`**（`MAIN_REASONING_POLICY`。[Decision 0076](../../docs/decisions/0076-main-kv-context-under-coexistence.md) の 1、Approved。2 の GPU の Run は 2026-10-11 に合格）は、この Request の Prompt の見積もり（`estimate_prompt_tokens`: 直前の `usage.prompt_tokens` + 直前の `completion_tokens` + その後の Tool の結果の UTF-8 の Byte ÷ 3。直前の答えがなければ `None` で何も外さない）が 32,768 を超えたら、直近 2 つより前の Assistant の Message の `reasoning_content` と `reasoning` を外します（本文・Tool 呼び出し・Tool の結果は外しません）。Benchmark と同じ `KeepAllReasoning`（入力を変えない写し）は `LocalModelSetup(reasoning_history=KeepAllReasoning())` で選べます。Reasoning は DB・Log・Audit・`NodeResult` に書かず、外した Reasoning は保存も Log もしません（Log には `reasoning_chars` の文字数だけ） |
| `chat.py` | `ChatCompletionsClient`: OpenAI 互換の `/chat/completions` への非 Stream の 1 回の呼び出し（httpx。環境の Proxy を使わず、Redirect を追わない）。答えの文・Reasoning（`reasoning_content` / `reasoning`）・Tool 呼び出し・`usage`（無ければ `None`。0 にしない）。失敗は表の `RuntimeFailure` だけ（繋がらない・503 → `SERVER_UNAVAILABLE`、CUDA OOM → `OUT_OF_MEMORY`、`maximum context length` → `CONTEXT_LIMIT`、全体の Timeout → `TIMEOUT`、壊れた・大きすぎる答え → `MALFORMED_RESPONSE`、その他 → `OTHER`）。Server の Error の本文は印を探すだけで、Log・例外・保存に出しません。Compute の Lease の内側でだけ使います |
| `local.py` | `LocalAgentRuntime`（Decision 0083 の段階 3。下の「[Local の Agent の Runtime](#local-の-agent-の-runtimeissue-208decision-0083-の段階-3)」） |
| `preferences.py`・`wiring.py` | #38 の Model の Interpreter（`ModelPreferenceInterpreter`。本人の文と候補を JSON の Data として渡し、`enable_thinking: false`）と、`LocalModelSetup` / `build_preference_interpreter`（`create_app(local_model=...)`。[Inferred Preference の確認 Flow](#inferred-preference-の確認-flowissue-38paw-044decision-0081)） |

`NodeOutcome.failed(..., escalate=True)` と `_retry_step` の扱いは [Node ごとの Retry / Escalate](#node-ごとの-retry--escalate) の表のとおりです（Decision 0007 / 0021 の一部 Supersede）。

Test は `tests/test_agents_failures.py`（表の各行と不変条件）、`test_agents_reasoning.py`、`test_agents_chat.py`（Fake の Server: `httpx.MockTransport`）、`test_agents_preferences.py`（Fake の Server と `compute_support` の Fake の GPU。実 PostgreSQL の Service の Test は `PAW_TEST_DATABASE_URL` がないと Skip）、`test_orchestrator_escalate.py`（実 PostgreSQL）です。GPU・Network・本物の CLI は使いません。

## Local の Agent の Runtime（Issue #208、Decision 0083 の段階 3）

`agents/local.py` の `LocalAgentRuntime` は、Local の Main Model（Qwen3.8-27B-FP8、vLLM の OpenAI 互換 API）で Node の 1 回の試行を Tool loop として動かす Orchestrator の `AgentRuntime` です（Decision 0083 の 2・5・7・8・10、Approved）。

- **Model から見える形は Benchmark の Harness と同じ**: System Prompt（Workspace の場所だけを差し込む）、`bash`・`str_replace`・`write_file`・`submit` の 4 つの Tool と引数（`submit` に `changed_files` を足すことだけが違う）、`tool_choice: auto`、Tool の出力の 12,000 文字の切り詰め（前後を残す）、Tool を呼ばない応答への催促（3 回目で終わり）、60 Step、`max_tokens` 16,384、Prompt 120,000 token、Sampling は Model の既定。Worktree のない Node（Planner・Researcher・Reviewer・読むだけの Worker）は編集の Tool がなく、`bash` は読み取り専用（`repo.shell.read`）。Planner は `submit_plan`。Repository が 2 つ以上なら `/workspace/<repository id>/`（`bash` は `repository` を指定する）。
- **実行はすべて Tool Broker を通る**（`NodeTools.call` → `paw_backend.sandbox` の Tool）。Path は Model の `/workspace/...` を Node の Worktree（`NodeAssignment.worktrees`）または読む Root（`NodeAssignment.roots`、新しい欄）の Host の Path に直してから渡し、`/workspace` の外と `.git` は Broker の前に拒否します。
- **`submit`**（Worker）: `repo.git.changes`（起点からの差分: Commit 済み・未 Commit・未追跡）と `changed_files` を突き合わせ、違えば差を Model に返して直させ（3 回まで。超えたら `InvalidNodeResultError`）、Worktree の中に入れ子の Repository（git が `sub/` と一覧する、自分の `.git` を持つ Directory。`repo.git.changes` の `nested`）があれば何も Commit せずに消させ（Decision 0090 のリスク。Gitlink として Commit されるのを防ぐ。`repo.git.commit` もその Path を拒否）、合えば未 Commit の申告 Path だけを `repo.git.commit`（決まった作者 `Personal AI Workspace Agent <agent@paw.invalid>`、Trailer `PAW-Node: <Task>/<Node>`）で Commit します。`NodeResult.commit` は Branch の `HEAD`（起点のままなら空）、Repository が 2 つ以上なら `artifacts` の `commit:<repo id>:<sha>`。`test_result` は Model の申告を使いません。
- **起点**（`refs/paw/base/<branch>`）: `GitWorktreeCoordinator.prepare_node` が Branch を作って上流の Merge を終えた直後に一度だけ作り（`update-ref` の Create-only）、以後は読むだけです（`NodeWorktree.base_commit`）。Ref が失われた既存の Branch は、First-parent の履歴で Node 自身の `PAW-Node` Trailer のない最新の Commit から作り直し、決められなければ `WorktreeUnavailable`（`base_unknown`）です。
- **Reasoning と KV**（Decision 0076 の 1・3）: Request の前に履歴を `ReasoningHistoryPolicy.prepare(messages, prompt_tokens=estimate_prompt_tokens(...))` に通し、返った Message を以後の履歴にします（既定は Main の `DropOlderReasoning(keep_last=2, min_prompt_tokens=32_768)`）。同じく Request の前に `compute.current_lease()`（`HybridRuntime` が Local の Runtime の Task にだけ置く Lease）を「Prompt の見積もり + `max_tokens`」に `resize` し、`CONTEXT_TOO_LONG` は Context の上限（`RuntimeError`、`escalate=True`）で終えます。
- **Token**（Decision 0083 の 5）: 応答ごとに `prompt_tokens + completion_tokens` をその場で `NodeBudget.charge(TOKENS)`、`usage` のない応答は見積もり（Request の Byte / 3 + `max_tokens`）。GPU 時間は `HybridRuntime`。
- **承認**（Decision 0083 の 7）: 待たずに「承認が要るので実行していない」と返し、同じ呼び出しは承認の ID 付きで呼び直し、残った承認は `unresolved_questions` に Tool 名と承認の ID だけで載せます。
- **時間**（Decision 0083 の 8）: 1 回の HTTP は Node の残り時間（`LocalAgentLimits.node_seconds`、Orchestrator の Node の Timeout）と 15 分の小さい方。取り消しと `NodeStopped` は上げます。失敗は `failures.py` の表のとおり。
- **組み立て**: `create_app(compute=..., local_model=LocalModelSetup(base_url="http://127.0.0.1:18080/v1"), sandbox=SandboxSetup(SshSandboxRunner(...), shim_base="/run/paw-sandbox", shim_group=<gid>), orchestrator_config=...)` のとき、Tool Broker に Repository の Tool を足し（`ToolRunner(execution_timeout=300)`）、`local_runtimes` に `LocalModelSetup.agent_label`（既定 `local`）として `LocalRuntime(LocalAgentRuntime, deployment="main", local_model="Qwen3.8-27B-FP8")` を足します（`HybridRuntime` が包む）。Lifespan が使われない Sandbox を止め、終了時にすべて止めます。Queue を Claim する Worker（`Orchestrator.serve`）はまだ起動しません（Decision 0047 の 5）。
- **Model の Server**（Decision 0083 の 12）: `deploy/systemd/paw-llm-main.service` に `--reasoning-parser qwen3 --enable-auto-tool-choice --tool-call-parser qwen3_coder` を足しました（Deploy への反映は Human）。共存の値（Decision 0073 の 2・0075・0076 の 4。共存の確認 Run と同じ `--gpu-memory-utilization 0.51 --max-model-len 131072 --max-num-seqs 8`）と `--language-model-only`（Vision の部分を Load しない）も Unit に書いてあります（付けないと vLLM の既定の 262,144・0.92 になり、他の Deployment と共存できません。#208 の GPU の Smoke）。Test は `tests/test_llm_main_unit.py`。KV の使用率は `DeploymentCommands(metrics_url="http://127.0.0.1:18080/metrics")`（Unit の Port）。

Test は `tests/test_agents_local.py`（Fake の Server と Fake の `NodeTools`: Request の形、Tool の経路、上限、Token、Reasoning の方針、Lease の `resize`、承認、`submit`）、`test_agents_local_wiring.py`（組み立て）、`test_sandbox_commit.py`（本物の git と Tool Broker: 起点の Ref、差分、Commit）、`test_ssh_git_wrapper_sandbox.py`（Wrapper の `update-ref`・起点の履歴・`ls-files`・`add`・`commit` の形と、Wrapper を通る差分と Commit）、`test_compute_runtimes.py`（`current_lease`）。GPU は使いません。

## CLI の Session の土台（Issue #208、Decision 0083 の段階 4a）

Codex / Claude Code の CLI の Runtime（段階 4b。Decision 0016 の前提の Secret Store と Network の方針が決まってから）が使う、外部へ送る順序と Session の計上の土台です。**CLI も Adapter も Proxy もまだありません**（Test は Fake の Session の Adapter だけ）。本番の組み立ても変えません。

- **`ConnectionService.execute_session(principal, context, kind, SessionRequest, *, gate=None)`**（`connections/session.py`・`service.py`、Decision 0083 の 1・5）: `execute` と同じ確認と順序に加え、Session の最低の枠（Task の `TOKENS` の残りが `SESSION_MIN_TOKENS` = 50,000 以上。足りなければ `TaskBudgetError(task_token_floor)`、何も書かない）。Admission の後に `gate`（呼び出し側の Placement の記録）を呼び、失敗したら何も送らずに行を `cancelled` で閉じる。Adapter（`AgentSessionAdapter.run_session(secret, AgentSessionRequest)`）は Turn ごとに `on_usage(input, output)` を呼び、Service はそれを **1 つの Transaction で**、Worker の Queue の Lease の確認（`TaskQueue.holds_lease` と同じ規則、DB の時計）・Session の行の Token への加算・Task の Budget への計上（`BudgetTracker.record_in` をそのまま使う。Run の Fence を含む）として書きます。Lease を失った・Run が替わった・Budget が尽きたときは何も書かずに `False` を返し、Adapter は CLI を止めます（`SessionResult.stopped`）。終わりの精算は合計から途中の分を引いた残りだけ（合計が少なくても引き戻さない）、合計が分からなければ `UNKNOWN_SESSION_TOKENS` = 200,000 から途中の分を引いた残り。取り消しも精算してから上げます。
- **Migration `0194`**（`down_revision` は `0193`）: `connection_usage.session`（既定 `false`）を足し、CHECK `no_tokens_in_flight` を Session の行以外に限る。Reaper は Session の行の数えた Token を保って閉じます。`paw_compatibility` は `expand`。
- **`NodeAssignment.connections`**（`orchestrator/gateway.py` の `NodeConnectionGateway`）: `Orchestrator(connections=..., principals=...)` のとき、DAG の Node の試行に、その試行の Context（その時点の Run と Queue の Lease）と Task の作成者の現在の Principal で `execute_session` を呼ぶ口を渡します（Planner の呼び出しには渡さない）。Service が止めた Session は `NodeStopped`（Budget・Lease・Run）。
- **`agents/cloud.py` の `CloudGate`**（Decision 0083 の 1）: `CloudPolicy.allows` → `execute_session` の Admission → `placement.record(CLOUD, ...)`（Gate の中）→ Adapter の順。どれかが拒めば何も送らず、拒否は失敗の表の `RuntimeFailure`（`cloud_policy_denied`・`connection_quota_exceeded`・`token_floor`・`connection_unavailable`）。Policy・Placement・Connections のどれかがなければ拒否します（Fail closed）。
- **`HybridRuntime` の Cloud の経路**: Cloud の Runtime が `run_as_fallback` を持てば、`HybridRuntime` は `CloudPolicy` を確かめて `run_as_fallback` を呼ぶだけにし、Placement の記録はその Runtime の Gate に任せます（持たない Runtime は今までどおり）。

Test は `tests/test_connections_session.py`（実 PostgreSQL: 最低の枠、Turn ごとの計上、Lease・Run・Budget による停止と何も書かないこと、残りだけの精算、見積もり、Gate、取り消し、Schema、Reaper、Lease の SQL と `TaskQueue.holds_lease` の一致）、`test_agents_cloud.py`（`CloudGate` の順序と拒否、`NodeConnectionGateway`）、`test_compute_runtimes.py`（`run_as_fallback`）。

## Secret Store（Issue #208、Decision 0087 の 1・2、段階 4b の 1）

共有の Codex / Claude の Connection の Credential を置く、Backend の暗号化した File の Store です（`connections/secret_store.py` の `FileSecretStore`）。配備は [`deploy/secret-store/README.md`](deploy/secret-store/README.md)。**CLI の Runtime はまだありません**（段階 4b の後の PR）。

- `PAW_SECRET_STORE_DIR` の下に Handle（`cred_` + 32 桁の 16 進）ごとの Directory（0700）、版ごとの File（`v<N>.bin`、0600）。中身は AES-256-GCM で、追加の認証データに Handle・版・種類（`codex` / `claude`）を入れるので、別の Handle・版に移した File や種類の違う登録は復号できない。主鍵（32 Byte）は systemd の `LoadCredentialEncrypted=paw-secret-key:...` で `paw-backend.service` と管理 Command の一時の Unit にだけ渡し、`$CREDENTIALS_DIRECTORY` から読む（環境変数の File には置かない）。
- 書き込みは一時名 → `fsync` → `rename` → Directory の `fsync` の後にだけ Handle・新しい版を返す。`rotate`（Backend 内部の `ConnectionService.rotate_credential`。同じ Connection の同じ Handle、Audit は System の `connection.rotate`）は「今の版が渡した版のときだけ次の版を書く」Compare-and-swap。
- 平文を入れる口は Server の上の `python -m paw_backend.cli connection-credential put --kind codex|claude`（標準入力だけ。出力は Handle だけ。Audit は System の `connection.credential_store` で、理由に種類・版・Handle（`codex:v1:cred_...`）、値は残さない）だけ。Wrapper の `paw-connection-credential-put` が `systemd-run` で鍵を読み込んだ一時の Unit で動かす。
- `ConnectionService(credential_store=...)` のとき、`connect` / `replace_credential` は Handle の Lock（`flock`。Process をまたぐ）の中で「Store がその種類の Credential として持つ」ことを確かめてから DB に書く（違えば `CredentialNotStoredError`）。置き換え・切断で外した Handle は、その Lock の中で DB の参照がもうないことを確かめてから消す。登録されなかった Handle（24 時間後）と置き換えから 24 時間たった古い版は、`connection_reaper.py` の周期の掃除（`FileSecretStore.collect`、Handle ごとの Lock の中で参照を DB に問う）で消え、消した数を System の `connection.credential.collect` の Audit に残す。
- Store が読めない（Directory の Mode・所有者が変わった、版が復号できない）ときは、System Health の `connections` が `CRITICAL`（理由 `secret_store_unavailable`）になる。Store の Directory は Restore Point の Directory（既定の `/var/lib/paw/restore-points` と `/etc/paw/release.toml` の `restore_point_dir`）とも重ねられない。
- `PAW_SECRET_STORE_DIR` を設定したのに鍵が渡されていない・Directory が Backend の User の 0700 でない・Release / Recovery / Projection / Web の配布物と重なるときは、Backend は起動しない。Backup と Recovery には入れない（Restore の後は入れ直す）。

Test は `tests/test_connections_secret_store.py`（File だけ: 暗号化・認証データ・Compare-and-swap・Lock・掃除・Directory と鍵の確認）、`test_connections_credential_store.py`（実 PostgreSQL: 登録の確認・置き換えと切断での削除・`rotate_credential`・掃除の参照）、`test_credentials_cli.py`（管理 Command と Audit）、`test_connections_reaper.py`（周期の掃除）。

## Egress の Proxy（Issue #208、Decision 0087 の 3、段階 4b の 2）

CLI の Session の Container（`--network none`）から Provider へ出る唯一の道の `paw-egress` です（[`deploy/egress/paw_egress.py`](deploy/egress/paw_egress.py)、標準ライブラリだけ）。配備は [`deploy/egress/README.md`](deploy/egress/README.md)。Unix Socket だけで受け、`CONNECT <許可した Host 名>:443` だけを、Proxy 自身が引いた Global な Address にだけつなぎ、TLS はそのまま中継します（Credential を足さない）。Container の中の転送（`paw_egress.py forward`）が `127.0.0.1:<Port>` を Socket につなぎ、CLI には `HTTPS_PROXY` を渡します。nftables の例（`paw-egress.nft`）は、その Account の外への通信を DNS と Global な Address の TCP 443 に絞ります。**CLI の Runtime はまだ使いません**（後の PR）。Test は `tests/test_egress_proxy.py`。

Session ごとの Socket と Proxy（[Decision 0091](../../docs/decisions/0091-egress-per-session-socket.md)、Issue #239）: Socket は CLI の Session の Unit が引き込む systemd の Template の Socket（`paw-egress-session@<uuid>.socket`、`/run/paw-egress/session/<uuid>.sock`）で、Session の Unit と一緒に止まり、Proxy も Session ごとに 1 つ（`paw-egress-session@<uuid>.service`、`serve --session <uuid>`、`paw-egress.slice`）。Container には自分の Session の Socket だけを Mount し、Proxy は受けた Socket で Session を知る（`X-PAW-Session` の Header と共有の `paw-egress.socket` は外した。配備済みの Host の移行の手順は README）。上限は Session ごとに同時 16・新しい接続 1 秒に 20（超えた分は 10 秒に 1 行で数える）、Host 全体で生きている接続 64（`/run/paw-egress/slots/` の `flock`）。Log は接続の始まり・60 秒ごと・終わりの行（`conn=`、Byte 数は前の行からの差分）と、止まるときの集計の 1 行。Backend は CLI の Session を起動するとき `CLI session started: session=<uuid> task=<id> node=<key> connection=<id> cli=<claude|codex>` の 1 行を書く（`AgentSessionRequest.connection_id` は Service が Admission の Connection を入れる）。

## CLI の Session の PAW の Tool（MCP の Bridge。Issue #208、Decision 0083 の 6、段階 4b の 3a）

CLI（Claude Code・Codex）は組み込みの Tool を止めて動かし（Decision 0087 の 4）、使える Tool は PAW の Tool だけです。**CLI の Runtime はまだありません**（後の PR）。

- **`agents/toolkit.py` の `NodeToolkit`**: Local の Model の Loop（`local.py`）にあった Node の試行の Tool（`bash`・`str_replace`・`write_file`・`submit`、Planner の `submit_plan`）と、その承認の扱い・`submit` の直させ方・Commit を、そのまま取り出したもの。`LocalAgentRuntime` はこれを使い、振る舞いは変わりません（`tests/test_agents_local.py` はそのまま通る）。
- **`agents/bridge.py` の `McpBridge`**: その Toolkit を MCP の Server（stdio の枠組み = 1 行 1 つの JSON-RPC 2.0）として Session の Directory の Unix Socket（0660）で出す。最初の 1 行の Handshake の Token（定数時間の比較）が合うまで何も答えず、同時に 1 接続だけ。`initialize`・`ping`・`tools/list`・`tools/call` だけを答え、呼び出しは 1 つずつ Toolkit（Tool Broker）を通す。`notifications/cancelled` を受けたら、MCP の Cancellation（2025-06-18）のとおり、その ID の実行中の Request を止めて応答を送らない（知らない ID・終わった Request・形の壊れた通知は無視。`initialize` は取り消さない。取り消しは試行の終わりではない）。`submit` の成功（`outcome`）と試行の失敗（`failure`。`RuntimeFailure`・`NodeStopped` など）で終わり（`ended`）、その後の呼び出しは拒否する。呼び出しの引数・結果は Log に書かない。
- **`deploy/cli-session/paw_mcp_relay.py`**（標準ライブラリだけ）: CLI の Container の中で CLI が起動する MCP の Server の Command。Mount された Socket につなぎ、Token を File から読んで Handshake を送り、あとは CLI の stdin / stdout を行ごとに中継する。

Test は `tests/test_agents_bridge.py`（一時 Directory の Unix Socket、Fake の Toolkit と本物の `NodeToolkit`、本物の Relay の Program）。

## Claude Code の Runtime（Subscription の Token。Issue #208、Decision 0083 の 1・5・6・8 と Decision 0087 の 4、段階 4b の 3b）

`agents/claude_cli.py` の `ClaudeCliRuntime`（Orchestrator の `AgentRuntime`）と `ClaudeSessionAdapter`（`ConnectionService` の Session の Adapter）、`agents/claude_stream.py`（`stream-json` の読み取り）、`agents/cli_session.py`（Session の Directory・起動の口）です。**CLI の段は `runtime.toml` の Ladder が名指したときだけ組み立てる**（Decision 0099 の「PR の分け方」6。`agents/cli_wiring.py`）。本番の起動の口は `SystemdLauncher`（下）、子 Process として動かす `SubprocessLauncher` は開発と Test 用です。

- Runtime は試行ごとに Session の Directory（0750）を作り、`NodeToolkit` を `McpBridge` で出し、`CloudGate`（`CloudPolicy` → Admission → Placement → Adapter）で Session を送る。結果は Bridge のもの（`submit` の Outcome か、試行を終えた失敗）で、どちらもなければ `no_submission`。Planner には使わない（Decision 0083 の 1）。Session の準備・起動の口の例外（CLI がない、Directory を作れないなど）は Local の Runtime と同じく `ErrorClassifier.from_error` で分類する（`NodeStopped`・取り消し・`MemoryError` はそのまま上げる）。`run_as_fallback` で `HybridRuntime` の Cloud の経路にも使える（Gate の拒否は `ComputeUnavailable`）。
- Adapter は CLI を Decision 0087 の 4 の Option（`-p`・`--output-format stream-json --verbose --include-partial-messages`・`--tools ""`・`--strict-mcp-config --mcp-config`・`--allowedTools "mcp__paw__*"`・`--permission-mode dontAsk`・`--no-session-persistence`・`--setting-sources user`（`CLAUDE_CONFIG_DIR` は Session の空の Directory）・`--settings`・`--restricted`）と、Subscription の Token を `CLAUDE_CODE_OAUTH_TOKEN`（起動の口に `Secret` で渡す。引数・Log に出さない）、Task を stdin で起動する。
- `system/init` が PAW の Tool（と外せない `EndConversation`）と接続済みの `paw` の Server だけでなければ止める（Service には `invalid_response`、Node の失敗は対応していない CLI として `RuntimeError` の `unsupported_cli`・`escalate=True`。Decision 0087 の 4）。Model の呼び出しごと（`message_start` の入力 + Cache、`message_delta` の本当の出力）に `on_usage` で報告し、`False` なら止める。`message_delta` の出力がない版は止める。始まって終わっていない（報告していない）呼び出しがあるうちの `result`・出力の終わり・次の `message_start` は `invalid_response`（途中の計上の Budget の確認を飛ばさない）。Bridge が終わった（`submit`・失敗）ら止める。認証の失敗の `api_retry` は `expired`。終わりの合計は `result` の `modelUsage`（無い・0 は不明として Service の見積もり）。Token の数が欠けた・負・整数でないときは 0 と読まずに `invalid_response`（Cache の数だけは欠けても `null` でも 0）。Adapter が拒んだ Session（`invalid_response`）は、`submit` があっても Bridge の Outcome にしない（`system/init` を確かめる前の `submit` など）。止め方は SIGTERM → 5 秒 → SIGKILL。
- `SessionRequest.attachment` / `AgentSessionRequest.attachment`: 呼び出し側から Adapter への Session ごとの材料（Directory・Bridge・Token の File）。Service は読まずにそのまま渡す。
- `local.py` の Prompt の選び方を `node_prompts` に取り出した（Local と CLI が同じ Prompt を使う）。

Test は `tests/test_agents_claude_cli.py`（本物の Runtime・Adapter・Bridge・Relay・起動の口、Fake の `claude` = `tests/fake_claude_cli.py`、`execute_session` の代わりの Fake）。

## CLI の Session の本番の起動の口（Issue #208、Decision 0083 の 6、段階 4b の 3c）

`agents/cli_session.py` の `SystemdLauncher` と [`deploy/cli-session/`](deploy/cli-session/README.md)（Template Unit `paw-cli-session@.service`・その Program `paw_cli_session_run.py`・polkit の規則・Image の `Containerfile` と `start-claude`・設定の例）です。**CLI の段は `runtime.toml` の Ladder が名指したときだけ組み立てる**（Decision 0099 の「PR の分け方」6。`agents/cli_wiring.py`）。配備と Rootless の Podman の確認は Human が行います。

- Backend は Session の Directory（`/run/paw-cli/<uuid>`、Group `paw-cli-bridge`）に `launch.json`（CLI の引数と許可した名前の環境変数）・`credential.env`（`CLAUDE_CODE_OAUTH_TOKEN` の 1 行、0640）・`prompt` を書き、`stream.sock` で待ってから `systemctl start --no-block paw-cli-session@<uuid>.service`（polkit はこの名前の `start` / `stop` だけを許す）。CLI の stdout はその Socket に来る。止めるのは `systemctl stop`（Unit が SIGTERM → 5 秒 → SIGKILL、Container を消す）。
- Unit の Program（`paw-agent-cli`、硬くした Unit）は UUID・Digest で固定した Image・環境変数の名前・Credential の行の形を確かめ、`podman run --rm --network none --read-only --cap-drop all --userns keep-id` で Session の Directory を同じ Path に、自分の Session の Egress の Socket（`<egress_session_dir>/<uuid>.sock`。無ければ拒否。Decision 0091）を Mount し、Credential は `--env-file` で渡す（引数に出さない）。Container の stdout / stderr は `--log-driver none`、Podman の Event は `podman --events-backend none` でどこにも記録しない（CLI の Stream と引数を journal に残さない。Issue #324）。
- Session の Directory の名前は `<base>/<uuid>` にした（Unit の Program が Id だけで見つけるため）。
- **Memory 不足（Issue #251、[Decision 0092](../../docs/decisions/0092-runtime-oom-kill-detection.md) の 4）**: Unit は `OOMPolicy=stop`・`MemoryAccounting=yes`、Program は `podman run --cgroups=split`（Container の cgroup を Unit の cgroup の下に置く）なので、Container の中の OOM Kill で Unit が `Result=oom-kill` で終わる。`systemctl stop` で `Result` は消えうるので、`_UnitProcess.stop()` は `systemctl stop` の**前に** `ActiveState`・`Result`・`ExecMainStatus` を読み、Unit が終わった・終わりかけ（`deactivating` / `failed` / `inactive`）なら覚える（`wait()` は覚えた終了 Code を返し、`oom_killed` が立つ）。CLI が自分で終わった（Stream が終わりに達した）後の `stop()` だけは、Unit が `active` から離れるのを最大 10 秒（0.2 秒ごと。`SystemdLauncher(unit_end_seconds=...)`）待つ。Backend が自分で止める（CLI がまだ動いている）ときは待たず、`active` のままなら何も覚えない（Backend が止めたものは OOM ではない）。Claude・Codex の Adapter は、`oom_killed` の Session で `submit` の結果がなければ、他の失敗より先に `AgentOutOfMemory`（`out_of_memory`、`escalate` なし）にする（予算の `NodeStopped` は今までどおり上げる）。`submit` の後の OOM は結果を変えない。
- Codex（`launch.json` の `cli` が `codex`。`SystemdLauncher.start_interactive`）: `codex app-server` は stdio の対話なので、Unit の Program は `stream.sock` を Container の stdin と stdout の両方にする。Image は設定の `codex_image`（Digest で固定。`Containerfile.codex` と `start-codex`）、`credential.env` と `prompt` はない（Codex の Login は `CODEX_HOME` の File。`credential.env` があれば拒否）、環境変数に `CODEX_HOME` を許す。

Test は `tests/test_cli_session_units.py`（Fake の `podman` と Fake の `systemctl`。Container・systemd・他の Account は使わない）。

## Codex CLI の Runtime（`codex app-server`。Issue #208、Decision 0083 の 1・5・6・8、Decision 0087 の 4、Decision 0089、段階 4c）

`agents/codex_cli.py` の `CodexCliRuntime` と `CodexSessionAdapter`、`agents/codex_app_server.py`（`codex app-server` の stdio の読み書き）です。**CLI の段は `runtime.toml` の Ladder が名指したときだけ組み立てる**（Decision 0099 の「PR の分け方」6。`agents/cli_wiring.py`）が、**確かめた版の一覧（`VERIFIED_VERSIONS`）にない版** では Credential を渡す前に止まります（Decision 0089 の 2 と Decision 0101: 記録用の Server の Smoke で、すべての Request の `tools` が `tool_check` を通った版だけを入れる。今は `0.156.1` だけ、#305）。

- Runtime は Claude と同じ（Session の Directory・`McpBridge`・`CloudGate`・`submit` の Outcome・`no_submission`・Planner には使わない・`run_as_fallback`）。Session の準備・起動の口の例外（CLI がない、Directory を作れないなど）は `ErrorClassifier.from_error` で分類する（`NodeStopped`・取り消し・`MemoryError` はそのまま上げる）。CLI（版の確認の Process も `app-server` も）を止められなかった（起動の後始末の止めの失敗を含む。取り消しが来ても止めは最後まで待つ）ときは Session の Directory を消さずに残し、試行は `adapter_error`（Claude と同じ）。
- Adapter はまず Credential なしで `codex --version` を読み、一覧にない版は何も起動しない。次に Session の `$CODEX_HOME/config.toml`（Tool に関わる既定で有効な Feature をすべて `false`・`web_search = "disabled"`・`update_plan` と `request_user_input` を無効・Telemetry と履歴なし・MCP の Server は `paw` の Relay だけで `required`・`enabled_tools`・`default_tools_approval_mode = "approve"`）を書き、`codex app-server --listen stdio://` を起動して `initialize`（`experimentalApi`）→ `thread/start`（`environments: []`・`approvalPolicy: "never"`・`sandbox: "read-only"`・`ephemeral`・PAW の System Prompt）→ `turn/start`（Task）。
- `thread/tokenUsage/updated` の `total` の増分を `on_usage` で報告（同じ値の再送は数えない、減ったら止める）。Item は閉じた対応（`userMessage`・`agentMessage`・`reasoning`・`contextCompaction` と `paw` の `mcpToolCall` だけを通す。実行できる Item・知らない `type`・Server からの Request は止める）。`unauthorized` は `expired`、`usageLimitExceeded` / `rateLimitExceeded` は `rate_limited`。
- ChatGPT の Login の `auth.json` は `CodexCredentials`（`place` / `collect`）が Session の `CODEX_HOME` に置いて回収する。実装は下の「Codex の ChatGPT の Login」の `CodexAuthFile`（Issue #239）。Handler が無ければ Session を始めない（`unavailable`）。Egress の Allowlist の Codex の宛先は Smoke の拒否の Log から決める（Decision 0087 の 4 の表。この Repository にはまだ入れない）。
- 起動の口は子 Process の `InteractiveSubprocessLauncher`（stdin を開いたまま。開発と Test）と、本番の `SystemdCodexLauncher`（#236 の `SystemdLauncher.start_interactive`: `stream.sock` が CLI の stdout だけでなく stdin も運ぶ。`credential.env` と `prompt` は書かず、`launch.json` の `cli` は `codex`。版の確認と `app-server` は同じ Session の Unit を順に起動する）。

Test は `tests/test_agents_codex_cli.py`（本物の Runtime・Adapter・Bridge・Relay・起動の口、Fake の `codex` = `tests/fake_codex_cli.py`（`rust-v0.162.1` の stdio の形）、`execute_session` の代わりの Fake）。

## Codex の ChatGPT の Login（Connection ごとに 1 Session の Lease と `auth.json` の書き戻し。Issue #239、Decision 0083 の 6、Decision 0087 の 4、Decision 0089 の 4）

`agents/codex_credentials.py` の `CodexAuthFile`、`connections/session_slot.py` の `SessionSlot`、Migration `0239`（`connection_session_leases`）です。**CLI の段は `runtime.toml` の Ladder が名指したときだけ組み立てる**（Decision 0099 の「PR の分け方」6。`agents/cli_wiring.py`）が、確かめた版の一覧（`VERIFIED_VERSIONS`）は `0.156.1` だけです（#305: 設定で PAW の Tool を直接渡し `skills` を止め、MCP の Resource の 3 つの Tool は Decision 0101 で許す。0.165.0 は `apply_patch` を渡すので入れない）。Egress の Allowlist に ChatGPT の宛先は入れていません（Smoke の拒否の Log から決める）。**`auth.json` の File の持ち主と Mode は [Decision 0095](../../docs/decisions/0095-codex-auth-file-owner-and-mode.md)（Approved）に依ります。**

- **Connection ごとに 1 Session（`exclusive_sessions`）**: `CodexSessionAdapter` は `exclusive_sessions = True`。`execute_session` は確認（認可・Budget・Session の最低の枠・Queue の Lease）の後、**Admission の前に** Connection の Session の枠（DB の Lease の行。Connection ごとに 1 行 = 種類ごと: 持ち主・`acquired_at`・`heartbeat_at`・`expires_at`、DB の時計）を最大 60 秒（暫定）待ちます。空かなければ `SessionSlotBusyError`（`ConnectionBusyError` の Subclass、`connection_busy`）で、`connection.use` の Audit も使用量の行も作りません。`CloudGate` はこれを `connection_busy`（`ConnectionError`・`escalate=True`、`HybridRuntime` の振り替えの経路では `ComputeUnavailable`）にします。期限の切れた行は他の Process が取り直せます（Takeover）。
- **Heartbeat と取れなくなったとき**: 持ち主は 10 秒ごとに期限を 300 秒先へ延ばします。延ばせない（行を失った・DB が答えない）まま「最後に確かめた延長を送った時刻 + 300 秒 − 240 秒」を過ぎたら、Lease が切れる前に自分の Session を取り消します（Decision 0083 の承認の条件 (2)。Adapter は CLI を止めて `auth.json` を書き戻してから終わる）。240 秒は本番の起動の口（`SystemdLauncher`、`systemctl` の 1 回は 30 秒まで）で止めるのに掛かりうる最悪（Unit の終わり方を読む約 100 秒 + `systemctl stop` 3 回の約 92 秒）と書き戻しの分です（`_UnitProcess` の終わり方の読み取りは時間でも 10 秒に区切った）。CLI を止められなかった（`UnitNotStoppedError`）Session は、Adapter が `AgentSessionRequest.cli_running` で知らせ、枠を返さずにこの Process が生きている間 Heartbeat を続けます（Operator が Unit を止める。Session に結び付けていない枠は Process が終われば期限で切れる。結び付けた枠は下の Decision 0096 のとおり回収まで残る）。Session は `unavailable` で失敗し、使用量は分からないものとして見積もり（0083 の 5 (d)）。枠は精算の後に返します（成功・失敗・拒否・取り消しのどれでも。`asyncio` の取り消しの中でも最後まで）。時間は `ConnectionService(session_slot_wait_seconds=..., session_slot_ttl_seconds=..., session_slot_heartbeat_seconds=..., session_slot_margin_seconds=...)`（既定が本番の値。Test だけが縮める）。
- **書き戻し（`write_back`）**: Exclusive の Session には、Secret Store（`credential_store` の `read`）から読んだ版の Credential と、その版に対する Compare-and-swap の書き戻し（`AgentSessionRequest.write_back`、`rotate_credential` を通す: Handle の Lock の中で、保存された版が渡した版のままのときだけ次の版を書き、System の `connection.rotate` の Audit）を渡します。結果は `WriteBack`（`written` / `stale`（誰かが先に書いた・Connection が別の Credential を指す）/ `failed`）。
- **枠を Session に結び付ける（Issue #280、[Decision 0096](../../docs/decisions/0096-codex-login-collect-after-unit-stop.md) の 2 B、Migration `0280`）**: Adapter は版の確認の後、**Login を置く前に** `AgentSessionRequest.bind_session(<Session の UUID>)` を呼び、枠の行に `session`（Session の UUID）・`secret_handle`（Session に渡した Credential の Handle。値ではない）・`expected_version`（渡した版）を Commit します（`False` なら Login を置かずに `unavailable`）。`session` のある行は、期限が切れても普通の取得（`acquire_session_slot`）では取り直されず、回収の Loop（`take_over_session_slot`: 期限の切れた行の持ち主の Compare-and-swap、`kept` にする）だけが引き継ぎます。すぐの書き戻しが版を進めたら行の `expected_version` も上げます（下げない。失敗しても回収は「行の版以上の今の版」を期待の版にするので困らない）。CLI を止められなかったら、枠を返すときに行を `kept` にし（`keep_session_slot`）、ERROR の Log（Session の UUID と `systemctl stop paw-cli-session@<uuid>.service`。Directory は消さない）と System の `connection.session_kept` の Audit（理由 `unit_running`。UUID は Log だけ）を出します。保つ Process は、結び付けた枠は延長だけを続け、延長が `False`（回収の Loop が引き継いだ・回収した・期限切れ）になったら手放します（取り直さない）。
- **Fencing（Decision 0096 の 2 の (a)）**: 結び付けた Session は、Unit の起動の前と書き戻しの前に `AgentSessionRequest.still_held()`（`SessionSlot.confirm`: 単調時計で最後に確かめた延長 + TTL を過ぎていないことと、いま延長できること）を確かめます。`False`（DB の誤りを含む）なら、その Session は以後ずっと何もしません（Unit を起動しない・書き戻さない・Runtime は Directory を消さない: `CodexAttachment.fenced`）。枠の行もそのまま残し（消さない・保たない）、回収の Loop に任せます。
- **回収（Issue #280、Decision 0096 の 1 D・2 の (b)・3・5、`agents/codex_collect.py`）**: `CodexLoginCollector.collect` の 1 回は (1) Fence（先に Session の Directory と `config` を 0550 にして作成を塞ぎ、その後で残っている `launch.json` を、その瞬間だけ Directory を 0750（Backend が書け、CLI の Group は辿れる: Unit がまだ動いているかもしれないため。0700 は停止を確かめた後の Tombstone だけ）にして消し、塞いだまま無いことを確かめる。戻り続けるなら枠を保って次の周期。CLI の Group は `auth.json` をその場で書き直せる）、(2) 停止の確認（`SystemdSessionUnits.stopped`: `systemctl show --property ActiveState,Job` が `inactive` / `failed` で Job なし、かつ Unit の `cgroup.events` が無いか `populated 0`。分からなければ止まっていない）。止まっていなければ `systemctl stop` を 1 回試みて次の周期へ（ERROR の Log に UUID と Command）、(3) `auth.json` の読み戻しと `ConnectionService.write_collected_login`（行の Handle の Lock の中で、Connection がまだその Handle を指すこと（違えば `detached`）、今の版が行の版以上であること（下回れば ERROR で枠を保つ）を確かめ、今の版と同じなら `unchanged`、違えば今の版に対する Compare-and-swap で次の版: `written`。その直前にも枠の延長を確かめる）、(4) もう一度停止の確認（崩れたら ERROR で枠を保つ）と、確かな結果を枠の行の `collected` に残す（`record_collection`。Login を消す前に。`finish_session` が一時に失敗した後の周期は、読み戻さずにこの結果で終える）、(5) 中身を消して空の 0550 の Tombstone にし、空と停止をもう一度確かめてから `ConnectionService.finish_session`（行を消す。`missing` / `invalid` は同じ Transaction で Connection に印。System の `connection.session_collected`、理由は結果の Code）。DB・Secret Store・`systemctl`・File の一時の誤りは枠と Directory を残して次の周期でやり直します。Egress の Unit・Socket の残りは ERROR の Log だけで、回収の条件にしません。周期は `keep_until_collected`（延長は別の Task で 10 秒ごと、回収は 60 秒ごと、`session_collect_interval_seconds`・暫定）。枠を保つ Process は `ConnectionService.attach_session_collector` で付けた Collector を使い、どの Backend の Process でも `CodexCollectionLoop` が 60 秒ごとに期限の切れた結び付けた行を引き継いで（1 つの Process だけが勝つ）すぐに回収を始めます。`create_app` は Database と Secret Store があり `PAW_CODEX_COLLECT_INTERVAL_SECONDS`（既定 60、0 で止める）が 0 でなければ、HTTP の層の `ConnectionService` の上でこの Loop を回します（Session の Directory は `PAW_CLI_SESSION_DIR`、既定 `/run/paw-cli`）。Operator の手順は `deploy/cli-session/README.md`（Directory を手で消さない）。
- **System Health の `connections`（Decision 0096 の 4）**: `session` があり `kept` か期限切れの行がある種類は `WARNING`（`unit_running:<kind>`、`<kind>_kept_sessions`）。回収が Login を読み戻せなかったときの Connection の印（`shared_connections.suspect_at`・`suspect_reason` = `missing` / `invalid`。枠の行を消すのと同じ Transaction で、Connection がまだその Handle を指すときだけ書く: `finish_session_slot`）がある間は `ERROR`（`collect_failed:<kind>`）。印は Health Check が `connected` を返したとき（`record_health`）と Credential の置き換え（`replace_handle`）で消えます。Health には数と Code だけで、Session の UUID は出しません。Egress の Unit（`paw-egress-session@*`）が動いていて CLI の Unit が動いていない Session があれば `WARNING`（`egress_unit_left`、`egress_units_left`。`systemctl list-units` で読む。Decision 0096 の 7）。
- **`CodexAuthFile.place`**: Credential（JSON の Object でなければ `ValueError`）を Session の `CODEX_HOME`（Session の Directory の `config/`）に新しい `auth.json` として書きます（0660、umask に関わらず `fchmod`。Group は Session の Directory の `paw-cli-bridge`）。Session の `config.toml` は `cli_auth_credentials_store = "file"`・`forced_login_method = "chatgpt"`。
- **`CodexAuthFile.collect`**: CLI を止めた後（失敗・取り消しの後も。Adapter は取り消しの中でも最後まで走らせてから取り消しを上げる）に読み戻し（Link は辿らない、大きさの上限あり）、置いた値と JSON として違えば `write_back` に渡します。JSON の Object でない・読めない・消えていたら書き戻さず Log（種類だけ。値は出さない）。Codex（`rust-v0.162.1`）は Refresh した Login を `auth.json` の Truncate と書き直しで保存する（Rename しない）ので、File の持ち主と Mode が残り Backend が読めます。
- 本番の Container（`deploy/cli-session/paw_cli_session_run.py`）: `CODEX_HOME` は Container の tmpfs（`tmpfs-mode=0700`、`chown=true`）で、その中に Session の `config.toml`（読み取り専用）と `auth.json`（読み書き）だけを Bind Mount します（書いてあるものだけ。版の確認の時はどちらもない）。Codex がそこに書くその他（Log・状態）は Container と一緒に消えます。`launch.json` の `CODEX_HOME` が Session の `config` でなければ起動しません。

Test は `tests/test_connections_session_slot.py`（本物の PostgreSQL と `FileSecretStore`、Fake の Exclusive の Adapter: Lease の取得・待ち・Timeout・Takeover・Heartbeat、`connection_busy` で Audit と行がないこと、取れなくなった枠の取り消し、書き戻しと Compare-and-swap の衝突、取り消しの後の書き戻し）、`tests/test_agents_codex_credentials.py`（`CodexAuthFile` と Fake の `codex` の `refresh`）、`tests/test_connection_session_lease_migration.py`（Migration の Up / Down）、`tests/test_connections_session_binding.py`（Decision 0096: 結び付けた行が普通の取得で取られないこと・回収の Loop の引き継ぎが 1 つだけ勝つこと・版が上がるだけなこと・`kept`・Connection の印とその消え方・`connection.session_kept` と Health・Fencing で行が残ること）、`tests/test_codex_session_collection_migration.py`（Migration `0280` の Up / Down と CHECK）、`tests/test_codex_session_collection.py`（回収の 1 回: Fence・停止の条件・読み戻し・Tombstone・失敗の分け方、`SystemdSessionUnits` の読み取り、`keep_until_collected`、Loop）、`tests/test_connections_codex_collection.py`（本物の PostgreSQL と `FileSecretStore` で、保つ Process の回収と Loop の引き継ぎ・版の突き合わせ・`detached`・`missing` の印と Health）、`tests/test_codex_session_collection_app.py`（`create_app` の組み込み）、`tests/test_cli_session_units.py`（Container の `CODEX_HOME` の Mount）、`tests/test_connections_grants.py`（App の Role の権限）。

Codex の ChatGPT の Login の運用の手順（Host の root と Owner / Admin。CLI の段を有効にする前に）:

1. Image と同じ版の Codex で、使い捨ての `CODEX_HOME` に Device Code の Login をする（版の Flag は `podman run --rm <codex_image> codex login --help` で確かめる。`rust-v0.162.1` の Source と、この Host の `codex-cli 0.156.1` の Help はどちらも `--device-auth`）:

   ```sh
   umask 077
   export CODEX_HOME="$(mktemp -d)"
   printf 'cli_auth_credentials_store = "file"\nforced_login_method = "chatgpt"\n' > "$CODEX_HOME/config.toml"
   codex login --device-auth      # 表示された URL と Code を Browser で入力する
   codex login status             # "Logged in using ChatGPT" を確かめる
   ```

2. `auth.json` を Secret Store に入れる（表示されるのは新しい Handle だけ）: `sudo paw-connection-credential-put codex < "$CODEX_HOME/auth.json"`（[`deploy/secret-store/README.md`](deploy/secret-store/README.md)）。
3. Owner / Admin がその Handle を Codex の Connection に登録する（初めては `ConnectionService.connect`、入れ替えは `replace_credential`。`admin.config.manage`）。**この操作の HTTP / 管理 Command の口はまだありません**（Claude の Token と同じ。別の Issue）。
4. 使い捨ての Directory を消す（その Login をこの Host で二度と使わない。使えば Refresh Token が回り、PAW の版が失効する）: `shred -u "$CODEX_HOME/auth.json"; rm -rf "$CODEX_HOME"; unset CODEX_HOME`。

## Tool Broker のファイル・Shell・Git の Tool と Sandbox（Issue #208、Decision 0083 の段階 2）

`paw_backend/sandbox/` は、Local の Model の Tool loop（段階 3 の `LocalAgentRuntime`）が Benchmark の `bash`・`str_replace`・`write_file` を Tool Broker を通して動かすための Tool と、その実行先の Sandbox です（Decision 0083 の 2・6・8、Approved）。**まだ本番の組み立てには配線していません**（Runtime と一緒に段階 3 で `ToolRunner(execution_timeout=300)` に `ToolExecutors({...WorkingSetExecutor..., ...RepoToolExecutor...})` を渡します）。配備と Server の確認は [`deploy/sandbox/README.md`](deploy/sandbox/README.md)。

| Tool | Class | PAW-025 の Capability | 範囲内の Level | 引数 |
| --- | --- | --- | --- | --- |
| `repo.file.write` | `write` | `project.repo.write` | `SCOPED_AUTO` | `path`（必須）・`content` |
| `repo.file.str_replace` | `write` | `project.repo.write` | `SCOPED_AUTO` | `path`・`old_str`・`new_str`（1 回だけ現れるときだけ置き換える） |
| `repo.shell.run` | `execute` | `project.repo.write` | `SCOPED_AUTO` | `workdir`（必須）・`command` |
| `repo.shell.read` | `execute` | `project.read` | `SCOPED_AUTO` | `workdir`・`command`（書けない Node の `bash`。読み取り専用の Sandbox） |
| `repo.git.read` | `read` | `project.read` | `AUTO` | `workdir`・`arguments`（Sandbox の `git` の Shim が呼ぶ。Model に Tool として見せない） |

- どれも触れる Path を必須の引数にするので、Broker はその Repository の ACL・Working Set の Role（`referenced` には書かず、実行もしない）・Scope の除外（`.git`・利用者の Checkout・他の worktree）で判定します。Executor は判定済みの Path の Symbolic Link が Repository の外へ出ないことをもう一度確かめます。
- **Sandbox**（`plan.py`・`pool.py`）: 呼び出しの Path を含む 1 つの Repository だけを Mount します。読み書きは書き込む Node 自身の worktree だけ（pin した git directory で確かめる。`.git` の File は読み取り専用で重ね直す）、それ以外は読み取り専用で Checkout の `.git` と git directory を Mask。どちらも Scope の除外の Path・`NodeWorktree.protected`・入れ子の他の Repository を空の tmpfs / File で Mask します（置けなければ起動せず `SandboxUnavailableError`、`PermissionError` の `sandbox_unavailable`）。Container は Task の作成者の Linux Account の Rootless の Podman で、`--network none`・CPU / Memory / PID の上限・認証情報なし。経路は Decision 0029 の SSH の Wrapper を広げた `paw-sandbox/v1`（`SshSandboxRunner`。単一 User の配備は `LocalWrapperSandboxRunner`。Backend の User は Podman・Docker を直接動かしません）。Node の試行と Repository ごとに 1 つ（並列の Node どうしも共有しない）を使い回し、Command の Timeout・取り消し・Node の終わり（`release`）・Idle（`reap_idle`）で止めます（SIGTERM、5 秒で SIGKILL。取り消しは止め終わってから上げる）。
- **Sandbox の `git`**（`gitargs.py`・`gitread.py`・`shim.py`）: Sandbox の中の `git` は、`/workspace`（Node の Repository）に向いた呼び出しでは Shim で（Decision 0090 の 1。`/workspace` の外、たとえば Test が `/tmp` に作る一時の Repository には Image の本物の git。振り分けは `deploy/sandbox/paw_git_front.py`。境界ではなく、安全は Mount と Mask）、引数を Sandbox ごとの Unix Socket（Token つき）で Backend に送り、Backend はそれを `repo.git.read` として **Tool Broker に通して** から、Host で `--git-dir` を固定した読み取りの git（`GitRunner`）を動かします。`status`・`diff`・`log`・`show` と決まった Option だけ、Revision は Node の起点（`refs/paw/base/<branch>`。段階 3 で作る。それまでは今の状態だけ）から `HEAD` までの Commit だけ（Tree・Blob・Tag の ID は拒否）、Pathspec は Backend が `:(literal)` で作り、除外の Path を `:(exclude,literal)` で常に外します。拒否は `git: <理由> (<code>)`・終了コード 128。
- 結果は JSON（`{"exit_code", "output", "truncated"}`、File の Tool は `{"ok": true}` か `{"error": "occurrences", "count": n}` など）で、`ToolRunner` が Redact します。Log には Path・Command・出力を書きません。

Test は `tests/test_sandbox_gitargs.py`（Shim の語の許可リスト）、`test_sandbox_gitread.py`（本物の git と `GitWorktreeCoordinator` の worktree で、範囲・Object の種類・除外の Path）、`test_sandbox_plan.py`、`test_sandbox_pool.py`、`test_sandbox_runner.py`、`test_sandbox_shim.py`（本物の Shim の Program と File の Helper）、`test_sandbox_git_front.py`（`git` の前段の振り分けと Image の `Containerfile`）、`test_sandbox_tools.py`（本物の Tool Broker を通る `bash` の中の `git` まで）、`test_ssh_git_wrapper_sandbox.py`（本物の Wrapper・Fake の `ssh`・Fake の `podman`）。Container・Podman・他の Linux User は使いません。

## Parallel Worktree / Integration Node

[PAW-035](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/31)（`paw_backend/integration/`、Orchestrator の継ぎ目 `paw_backend/orchestrator/workspaces.py`）で実装しました。**Migration はありません。** 設計は [要件](../../REQUIREMENTS.md)の「Repository isolation」「Review independence」に従い、要件が決めていない選択（置き場所と名前、Worker の branch の起点、統合の base・順序・方法、Conflict と未 Commit の変更の扱い、統合後の検査、PR / Push を行わないこと、後片付け、SSH の Wrapper の許可リストへの追加）は **[Decision 0036（Approved）](../../docs/decisions/0036-parallel-worktree-integration.md)** にまとめ、Human が 2026-09-28 に全点を推奨どおり承認しました（13 の Wrapper は条件つきで [#134](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/134)、PR の作成と Push は [#132](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/132)）。

```text
Worker a ─ worktree .paw-worktrees/<task>/<attempt>/<repo>/a   branch paw/<task>/<attempt>/a ─┐
Worker b ─ worktree .paw-worktrees/<task>/<attempt>/<repo>/b   branch paw/<task>/<attempt>/b ─┤ merge --no-ff（Node の順）
                                                                                              ▼
Integration ─ worktree .paw-worktrees/<task>/<attempt>/<repo>/_integration   branch paw/<task>/<attempt>/_integration
   ▼  （Conflict / 未 Commit: Task は waiting（user）。git の失敗: failed）
Task は evaluating ─→ IntegrationGate: Test → Evaluator → Review（integration worktree を検査）
   ▼
全部通れば target ごとに検査した Commit を paw/ の branch へ Push し PR を作って記録（#132。作れなければ evaluating のまま）
   ▼
completed（Merge Ready。Human が Merge を判断する）/ 通らなければ failed
```

- **Worker ごとの worktree / branch**: `Orchestrator` は、Role が `worker` で Grant に `project.repo.write` がある Node の試行の前に、`NodeWorkspaces.prepare_node` を呼びます。実装の `GitWorktreeCoordinator` は、Node の Scope の Checkout を持ち、Working Set の Role が `working` / `target` の Repository ごとに（`gets_worktree`。`referenced` と Role が解決できない Repository には作らず、統合もしません。Decision 0036 の 2）、`<home>/<workspace_subdir>/.paw-worktrees/<task>/<attempt>/<repository>/<node>` に branch `paw/<task>/<attempt>/<node>` の worktree を作り（または前の試行のものを再利用し）、依存する Worker の branch を取り込みます（Conflict は再試行なしで Node の失敗 `WorktreeConflict`）。Node の Scope は worktree を指し、**利用者の Checkout、integration worktree、Account の worktree の置き場所全体（`.paw-worktrees`。兄弟の Node や他の Task の worktree を含む）、自分の worktree の `.git` は `TaskScope.excluded_paths` で Scope の外**になります。自分の worktree は、置き場所の中にある Path Root として除外から切り出されます（`excluded_paths` の中に厳密に含まれる Path Root はその部分だけ除外を外す。除外された Repository には適用しない）。`derive_child_scope(worktrees=...)` は worktree の `.git` を常に除外し、`scope_within` はこの広げ方だけを受け入れます（親が除外した Path の中に、Backend が用意した worktree 以外の Root を足せない）。Runtime は `NodeAssignment.worktrees` で場所を受け取り、そこで Commit します。
- **Integration worktree への集約と Conflict の検知**: DAG が成功したら、`evaluating` にする前に `NodeWorkspaces.integrate` が、成功した Worker の branch を Repository ごとの integration worktree で Node の順に `git merge --no-ff` します。各 merge の前に `git merge-tree --write-tree` で Conflict を判定し、Conflict する branch で止まって（merge しない）、Node の key と File を返します。Task Log には Repository ID・Node の key・件数だけを書きます。Worker の worktree に未 Commit の変更があれば merge の前に止まります。integration worktree に進行中の merge（`MERGE_HEAD`。Human が Conflict を解消している途中）があれば、**中断せずに残し**、`dirty` として止まります。どちらも Task は `waiting`（`user`）で、Human が integration worktree で解消して Commit し、Unblock して Queue に戻すと、統合は解消済みの branch を通り過ぎます（冪等）。`merge-tree` が Conflict なしと判定した merge を git が拒んだとき（`index.lock` の競合、Timeout など）は Conflict ではなく git の失敗（`git_failed`。Task は `failed` で Retry できる）です。Timeout や出力の上限で Runner が例外を上げた merge も、git が始めた merge を `merge --abort` してから同じ失敗にします（残すと次の試行が `dirty` として Human を待つため）。
- **default branch へ直接統合しない**: Backend が書く branch はすべて `paw/` の下で、default branch が `paw/` の下の Repository は拒否します。統合では `push` / `fetch` / `checkout` / `reset` / `rebase` は使いません。利用者の Checkout の HEAD・作業ツリー・default branch は変わりません（Test が毎回確かめます）。PR の作成と Push は Gate の後の別の段です（下の「Push と PR の作成」。Decision 0036 の 10、#132）。
- **統合後の Test / Evaluator / Review**: `IntegrationGate.evaluate(task_id)` は `evaluating` の Task の integration worktree を、Test → Evaluator → Review の順に検査へ渡し（3 種すべて必須）、全部通れば Task を `completed`、通らなければ `failed` にします（Run と Version に Fence。integration worktree に未 Commit・未追跡の変更や進行中の merge があれば検査せずに `failed`（`dirty`）、検査の間に integration branch が動くか worktree が書き換わったら `failed`（`changed`）。完了した Repository ごとの Commit を Task Log に書く）。結果の記録は、Task 行の Lock の中で Task がまだ `evaluating` のときだけ行います（`update_attempt(..., in_state=TaskState.EVALUATING)`、違えば `TaskStateChangedError`。Cancel は Run を替えないので、Cancel の後に終わった検査が `passed` / `approved` を書かないため。Gate は `superseded` を返す）。結果は検査した Repository ごとの試行の `ReviewState`（`evaluation_result`、`review_status`。`update_attempt(repository_id=...)`）に記録し、検査の文章は保存しません。**Complete は `TaskService` が判定します**: Decision 0030 の 5 節は `target` の Repository に届いた PR（`open` / `merged`）を求めます。Gate に `publisher` を渡すと、下の「Push と PR の作成」で PR を作って記録してから完了にします。`publisher` がない、PR が `draft` / `closed`、統合結果のない `target` があるときは、結果を記録したうえで Task は `evaluating` のまま残ります（`requirements_not_met`）。Tool Broker が許可した書き込みがまだ動いているかもしれない間は、通った結果を記録できず、完了も失敗もしません（`not_recorded`。後で Gate をもう一度動かす）。実際の検査は別の Issue です（Protocol だけ）。
- **git は Task の作成者の Linux Account として**、配備の `GitRunner` で動きます（`SubprocessGitRunner`、または他の Linux User には `SshGitRunner`。Decision 0029）。worktree の確認は Local の File System ではなく git に尋ねるので、Backend が他の User の Home を読めなくても成り立ちます。**worktree の中の `.git` は信用しません。** worktree の中で動かす git の Command はすべて、Checkout の `.git/worktrees/<name>` を `--git-dir` / `--work-tree` で明示して動かし（`WorktreeGit.pin`）、その Directory が Checkout の worktree の Directory で、期待する branch を checkout していることを確かめます（Agent が作った `.git` の設定、たとえば Filter Driver は読まれない）。SSH での動作には、Wrapper の許可リストへの追加（Decision 0036 の 13、条件つきで承認済み。実装は [#134](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/134)）が要ります。
- **Push と PR の作成（[#132](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/132)、[Decision 0052（Approved）](../../docs/decisions/0052-integration-push-and-pull-request.md)）**: `IntegrationGate(publisher=GitHubPullRequestPublisher(...))` は、3 種の検査がすべて通り、検査の後に integration branch と worktree が変わっていないことを確かめた後、読み直した今の Scope で Working Set の Role が `target` の Repository ごとに、`publisher.publish` を呼んで PR を試行の Repository の状態（`update_attempt(pull_request=...)`）と Task Log に記録し、それから Task を完了にします。作れなかった Repository があれば Task は `evaluating` のまま（`not_published`。Task Log に `Pull request of repository <id> not made (<理由>)`）で、Gate をもう一度動かすとやり直します（冪等）。`GitHubPullRequestPublisher` は、(1) `project.pr.create` を Task の作成者の Agent の行為として Authorizer で判定し（作成者の今の権限・Repository の ACL・Project の状態。Audit は `REQUIRED`）、(2) Backend が登録した GitHub の Remote の URL へ、**検査した Commit** を `paw/<task>/<attempt>/_integration` に Force なしで Push し（`-c credential.helper= -c credential.helper=!<gh> auth git-credential push --quiet --no-follow-tags --no-recurse-submodules --no-signed -- <URL> <commit>:refs/heads/paw/...`。作成者の Linux User として配備の `GitRunner` で。Checkout の `push.followTags` / `push.recurseSubmodules` / `push.gpgSign` は打ち消し（[Decision 0062（Approved）](../../docs/decisions/0062-integration-push-fixed-form-no-options.md)）、Checkout の設定に Command を名指しする設定（`core.askPass` など。gh の Helper が Credential を返せないと git が動かす）・`include`・`url.<base>.insteadOf` / `pushInsteadOf`・`http.*` があれば、`SubprocessGitRunner` は Push の前に設定を一覧にして拒否し（`GitFailure.UNSAFE_CONFIGURATION`。SSH の Wrapper と同じ集合）、SSH の Wrapper も同じく拒否する）、(3) その branch の default branch に向けた PR を `gh api` で探し（一覧は `--jq` で判定に使う項目だけにし、比べる文字列は比べる値より 1 文字長いところで切る。1 回に求める件数は、名前の長さから gh の出力の上限 64 KiB に必ず収まる数（通常 100、とても長い名前では 35 程度）にし、Page が埋まっている間は次の Page も合わせて 100 件まで読む。一覧は GitHub の `base` で default branch に向けたものだけにする）、なければ Checkout の default branch に向けて作ります（`[PAW] <Task の title>`、本文は Task・試行・Commit・検査の種類ごとの結果だけで、検査の文章は入れません）。既存の `open` / `merged` / `draft` / `closed` の PR はそのまま記録し、`closed` のときに新しい PR は作りません。
- **本番の組み立て（Issue #155、[Decision 0056（Approved）](../../docs/decisions/0056-production-worktree-wiring.md)）**: `build_task_execution` は、Agent の Runtime が渡されて `Orchestrator` を組み立てるときだけ `GitWorktreeCoordinator` を作り、`Orchestrator(worktrees=...)` に渡します（Decision 0047 の 5。Runtime がなければ作らない）。`GitRunner` は配備のもの（`create_app(git_runner=...)`、既定 `SubprocessGitRunner()`。Backend の Process の User でない Account の git は `identity_mismatch` で拒否され、その Node は `WorktreeUnavailable`（`git_failed`）で失敗する。Fail closed）、Account は `LoginNameAccountDirectory`、`workspace_subdir`・git の Timeout・最小 uid は `RepositoryPolicy.from_settings(settings)` です。worktree の置き場所は Account ごとに `<home>/<workspace_subdir>/.paw-worktrees` と決まるので、別の設定も起動時の確認もありません（他の User の Home を Backend が読まないため。git が必要になったときに作る）。**worktree を受け取る Repository（Checkout があり `working` / `target`）がない Task は、Account を尋ねず git も動かさず、配線の前と同じく評価へ進みます**（`prepare_node` / `integrate` / `targets` が空を返す）。`IntegrationGate` は検査の実体（PAW-011 / PAW-013）がまだないため組み立てません。
- 状態の正本は git です（名前が ID から決まるので、Worker が死んでも次の Worker が同じ worktree を見つけます）。統合した Repository ごとに、試行のその Repository の worktree の状態に integration branch・Path・Commit を記録します（Multi-Repo でも全 Repository。Decision 0036 の 11。新しい HEAD はその Repository の Review と Evaluation の結果を戻します）。この記録に失敗したら（試行にない Repository を除く）、統合の失敗として Task を `failed` にし（`Integration failed (<型名>)`）、記録されていない HEAD を評価しません。Retry が統合と記録をやり直します。

| Module | 内容 |
| --- | --- |
| `orchestrator/workspaces.py` | 継ぎ目: `NodeWorkspaces` の Protocol、`NodeWorktree`、`IntegrationReport` / `RepositoryIntegration`、`WorktreeUnavailableError` / `WorktreeConflictError` |
| `integration/layout.py` | 名前と Path（純粋関数） |
| `integration/git.py` | `WorktreeGit`: worktree と merge の git の Command（固定の引数、固定の作者、署名しない） |
| `integration/coordinator.py` | `GitWorktreeCoordinator`: `NodeWorkspaces` の実装、`targets`（統合結果の場所） |
| `integration/gate.py` | `IntegrationGate`: Test → Evaluator → Review、`target` の PR の記録（#132）と Task の完了 / 失敗 |
| `integration/publish.py` | `GitHubPullRequestPublisher`: `project.pr.create` の判定、検査した Commit の Push、`gh api` での PR の検索と作成（#132） |

### 制限と未確認の点

- **SSH（他の Linux User）での動作は未検証です。** Test は、Test を実行する User 自身の一時 Repository と `SubprocessGitRunner` だけを使います（他の User の SSH 鍵・Home・Credential は読みません）。Server での確認手順は PR に書きました。
- `gh` を他の Linux User として動かす経路はありません（Decision 0029 は git だけを承認）。Backend と別の Linux User の Task では、Push は SSH の Wrapper で通っても PR は作れず（`gh` が `IDENTITY_MISMATCH` で拒否）、Task は `evaluating` に残ります（`not_published`、`github_failed`。Decision 0052 の 4）。
- PR の状態は作った・見つけた時点のものです。GitHub で後から閉じられても記録は変わりません（Decision 0052 の 10）。
- Application の Lifespan は、まだ `IntegrationGate` も `GitHubPullRequestPublisher` も組み立てていません（実際の検査が別の Issue のため）。
- worktree と branch は Task の後も残ります。削除は別の操作です（後の Issue）。
- git 2.38 以降が必要です（`merge-tree --write-tree`。`rev-parse --path-format=absolute` は 2.31 以降）。
- 読み取り専用の Node（Reviewer、Researcher、読み取りだけの Worker）は利用者の Checkout を読むので、DAG の中で Worker の後に置いた読み取り専用の Node は、上流の Worker の変更を見ません（Decision 0036 の 2、判断点 15）。統合後の Review は `IntegrationGate` が integration worktree で行います。
- worktree を受け取らない Worker（Checkout のない Repository だけを扱う Node）の Scope は、親の Scope のままです（worktree の置き場所を除外しない。Decision 0036 の判断点 16）。

### Test

`tests/test_worktrees_git.py`（名前・Path、`WorktreeGit`）、`tests/test_worktrees_coordinator.py`（実 git での worktree の作成・再利用・依存の取り込み・統合・Conflict・未 Commit・Repository ごとの状態・拒否、worktree を受け取る Repository がなければ Account を尋ねないこと）、`tests/test_orchestrator_worktree_scope.py`（Node の Scope と `excluded_paths`）は DB を使いません。`tests/test_orchestrator_worktrees.py`（Orchestrator が worktree を求める Node、統合、Conflict で `waiting`、再統合、git の失敗で `failed` と Retry、実 git での並列 Worker の統合）と `tests/test_worktrees_gate.py`（Gate と、Fake の Publisher での PR の記録・`not_published`・`target` だけ）は実 PostgreSQL を使います。`tests/test_integration_publish.py`（Push と PR の作成）は DB を使わず、実 git で Test の User の一時 Directory の bare Repository（GitHub の代わり）へ Push し、`gh api` のように答える Fake の `GhRunner` で PR を作ります（本物の Credential・Network は使いません）。`tests/test_orchestrator_composition.py` の `ComposedWorktreeTest` は、本番の組み立て（`build_task_execution`）の Orchestrator が、登録した Checkout の worktree を Worker に与えて統合することと、Checkout のない Task が配線の前と同じく評価へ進むことを、実 PostgreSQL・`RepositoryService`・`StoredTaskAuthority`・実 git で確かめます（Issue #155）。git の Test は、Test を実行する User の一時 Directory の Repository だけを使います。

## GPU / Compute Resource Scheduler

[PAW-036](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/32)（`paw_backend/compute/`、`paw_backend/cli/compute.py`。Migration はありません）で実装しました。設計は [要件](../../REQUIREMENTS.md)の「GPU / Compute Resource Scheduler」（FIXED）に従い、要件が決めていない選択（状態の置き場所、Admission の単位、Safety Headroom などの数値、Class の取り分と待ち行列の順、縮退を進める・戻す条件、Main Model の構成変更を自動で行わないこと、Exclusive の手順、Cloud へ回す条件、Context の見積もり、GPU 時間の計上）は **[Decision 0037（Approved。2026-09-28 に Human が 14 点すべて推奨どおりと承認）](../../docs/decisions/0037-gpu-compute-scheduler.md)** にまとめ、実装はその決定どおりです。数値はすべて `compute/limits.py` の暫定値で、`ComputeConfig` の設定で変えられます（DB に書いたものはありません）。
**Application への組み込みは Issue #165（下の「Application への組み込み」、[Decision 0058](../../docs/decisions/0058-compute-scheduler-application-wiring.md)、Approved）です。** Deployment が `create_app(compute=ComputeSetup(...))` を渡したときだけ動きます。本番の起動（`python -m paw_backend`）はまだ渡しません（実際の Model と Runtime は Benchmark（PAW-017 / PAW-019）で決まり、Runtime の Adapter と、`ComputeSetup` を設定から組み立てることは別の Issue です）。

**GPU の安全性**: Scheduler は GPU を**読むだけ**です。Probe（`NvidiaSmiProbe`）が実行するのは `nvidia-smi --query-gpu=index,uuid,name,memory.total,memory.used,utilization.gpu` と `nvidia-smi --query-compute-apps=gpu_uuid,pid,used_memory`（どちらも `--format=csv,noheader,nounits`）の 2 つだけで、Clock・Persistence・Power limit・Compute mode・MIG を変えず、GPU を Reset せず、Process に Signal を送りません（止めるのは Timeout か出力の上限（1 MiB）を超えた自分の `nvidia-smi` の子 Process だけ。出力は最後まで読みます: `nvidia-smi` は 1 行を複数回に分けて書くことがあり、最初の断片だけを読むと Probe が使えないと判断していました。PAW-037 で修正）。`test_compute_probe.py` が 2 つの Command を固定し、`compute/` の Code にそうした Option や `os.kill` がないことを確かめます。Model の Load / Unload / CPU fallback は注入した `ModelControl` を通してだけ行い、**Test は Fake だけを使います**（実際の Model を Load / Unload する Test、VRAM を確保する Test はありません）。

| Module | 内容 |
| --- | --- |
| `domain.py`、`limits.py`、`errors.py` | Resource class（Interactive / Coding / Support / Background / Exclusive）、Placement（Local GPU / Local CPU / Cloud）、Model の Role と常駐方針、縮退の段（`Relief`）、断る理由（`Refusal`）、暫定値 |
| `probe.py` | 読み取り専用の `NvidiaSmiProbe`（Command の Runner は注入）と、出力の厳密な Parse（使えない出力は `ProbeUnavailableError`） |
| `accounting.py` | Actual / Reserved の VRAM と Safety Headroom の勘定（純粋関数） |
| `concurrency.py` | KV Cache の Token による Admission と、Context 長に応じた並列数（純粋関数。下の Class の予約は取り分までとして数える: Decision 0076 の 3） |
| `metrics.py` | Runtime の `/metrics` から KV の使用率（`vllm:kv_cache_usage_perc`）を読む（Decision 0076 の 3） |
| `config.py` | `DeploymentSpec`（Model の Footprint: Weight + KV Cache Pool + Runtime Buffer + Workspace）、`ComputeConfig` |
| `control.py` | `ModelControl` の Protocol と、Admin が設定した Command を実行する `CommandModelControl`（GPU の Runtime の起動前にホストの `MemAvailable` を確かめる。Issue #182） |
| `host.py` | ホストの `MemAvailable`（`/proc/meminfo`）の読み取り（Issue #182） |
| `scheduler.py` | `ComputeScheduler`: Admission と待ち行列、縮退と常駐、Exclusive |
| `runtimes.py` | `HybridRuntime`（Orchestrator の Runtime。Local / Cloud）、`ScheduledMemoryWorker`、`ScheduledInterpreter`（Issue #208）、`PlacedEmbedder` |
| `usage.py`、`models.py`、Migration `0189` | `local_usage`（Local の Model での実行の使用量。Application の Role は SELECT / INSERT）と `PostgresLocalUsage`（Decision 0077） |
| `wiring.py` | Application への組み込み（Issue #165）: `ComputeSetup`、`LocalRuntime`、VRAM の警告の Sink `RecentVramWarnings`、HTTP の経路が使う `FullGpuController` |

### Admission（KV Cache に応じた動的な並列数）

Local の Agent は Model ごとに 1 つの Runtime を共有します。`acquire(ComputeRequest(class, deployment=..., context_tokens=...))` は、Model が GPU にあり、Probe の読み取りが新しく（15 秒以内）、Context がその Model の KV Cache の Pool（`kv_safety` 90% のうち、Class の取り分: Interactive 100% / Coding 95% / Support 85% / Background 70%）と `max_sequences` に収まるときに `ComputeLease` を返します。Runtime が KV の使用率を報告できるときは、予約と観測の大きい方で数えます。長い Context の Request が多いと同時数が減り、短いものが多いと増えます（`parallelism()` が今の数を返します）。入れない Request は Class 順・到着順の待ち行列で待ち、容量不足で待つ Request を後ろの Request が追い越すことはありません。Priority は開始順だけに効き、走っている仕事は止めません。

**会話の伸び（Issue #200、[Decision 0076](../../docs/decisions/0076-main-kv-context-under-coexistence.md) の 3、Approved）**: 走っている Request は `ComputeLease.resize(context_tokens)` で予約を変えられます（Local の Agent の Runtime が毎回の Request の前に「Prompt の見積もり + `max_tokens`」で呼ぶ。Runtime は #208 の PR 3）。予約の増加は**待たせず、Class の取り分と `kv_safety` を超えても認めます**（待たせると、互いの終わりを待つ Agent が止まりうるため）。超えている間は新しい Request が上限で待ち（上の待ち行列のまま）、予約が減ると入れる待ちを通します。Model の `max_context_tokens` を超える `resize` は `ComputeUnavailableError(CONTEXT_TOO_LONG)` で断り、予約は変えません。CPU の Lease は予約を持たず（上限だけ確かめる）、`CLOUD` の Lease は変わりません。下の Class の伸びで上の Class を締め出さないよう、Class C の新しい Request は、C と上の Class の予約はそのまま、C より下の Class の予約はそれぞれの取り分まで・その合計を下の Class の中で最も高い取り分までとして数えます（`concurrency.counted_tokens`。Interactive は少なくとも安全な Pool の 5%、Coding は 10% が残る）。伸びのない予約はどの Class も取り分の内側なので、数え方は前と同じです。

**KV の使用率の観測**: `DeploymentCommands(metrics_url="http://127.0.0.1:18080/metrics")` を与えた Deployment は、`CommandModelControl.kv_usage` が vLLM の `/metrics` の `vllm:kv_cache_usage_perc`（0〜1。Engine が複数なら最大）を読みます（`compute/metrics.py`）。読めないとき（応答なし・200 以外・Redirect・4 MiB 超・Sample なし・0〜1 の外）は `None`（観測なし）で、応答の中身は Log にも例外にも出しません。環境の Proxy は使いません。読み取りの Timeout は既定 2 秒（`metrics_timeout`、5 秒まで）です。

**Model の Server の Unit の終わり（Issue #251、[Decision 0092](../../docs/decisions/0092-runtime-oom-kill-detection.md) の 1・2、Approved）**: `DeploymentCommands(unit="paw-llm-main.service")` を与えた Deployment は、`CommandModelControl.unit_state` が `/usr/bin/systemctl show -p Result -p ActiveState -p InvocationID -- <unit>` を Shell なし・Timeout 10 秒で走らせ、3 行だけを厳密に読みます（`UnitState`。出力は Log にも例外にも出しません。D-Bus の既定の Policy で誰でも読めるので、polkit の規則も sudo も要りません）。Scheduler が読むのは、GPU に置いているはずの Deployment の Process が Probe で空になったとき・Unit を `start` する前（起動で前の `Result` が消えるため）・Runtime が `model_server_oom_killed(deployment, since=<Lease の granted_at>)` で問い合わせたとき（Unit がまだ `active` なら 0.5 秒ごとに最大 10 秒読み直す）だけで、動いている Unit を定期的には読みません。1 つの終わりは `InvocationID` で見分け、初めて見た時刻を残します。Deployment ごとに、最後に見た終わりと、直近 1 時間の `oom-kill` の終わり（最大 64 件）を Memory の中だけに持ち（DB には書きません）、`status()` の `oom_kills_last_hour`（Deployment ごと）と `model_server_oom_kills_last_hour`（合計）に出します。System Health の `compute` は、これが 1 以上なら `WARNING`（理由 `model_server_oom_killed`、数値 `model_server_oom_kills_last_hour`）です。`unit` のない Deployment はこの検出をしません。`paw-llm-main.service` には `OOMPolicy=stop` を書きました（Deploy への反映は Human）。

### VRAM の勘定と Safety Headroom

Probe が見る使用量（Actual）と、Scheduler が約束した量（Reserved: GPU に置いた Model の Footprint 全体と Exclusive の予約）を分けて持ちます。`committed` は Workspace の各 Model について予約と実使用の大きい方、それに Workspace のものでない使用（他の Workload、Unload したのに残った Memory）を足したもので、`available = total − headroom − committed` が 0 未満なら VRAM pressure です。Safety Headroom の暫定値は「4 GiB と GPU の 5% の大きい方」（96 GB で約 4.8 GiB）です。

`ModelControl.processes()`（`CommandModelControl` の `pids` Command）は、その Runtime の**全 Process**（systemd の Unit なら cgroup の `cgroup.procs`）を返してください。vLLM / SGLang は GPU Memory を `MainPID` の子 Process（EngineCore / TP Worker）が持つため、`MainPID` だけでは Model の Memory が他の Workload に見えます。返した Process が GPU に何も持たない Model は、Process が分からない Model と同じく「予約分を Probe が見る使用のうちに持つ」とみなすので二重には数えませんが（Decision 0037 の 12）、一部の Process だけを返すと、残りは他の Workload と区別できずに二重に数えます。

### 観測した空き VRAM による延期（Decision 0042、Approved）

Scheduler の外で動く Process（他の User の vLLM など）は Lease の勘定に見えませんが、Probe には見えます。[Decision 0042（Approved。方向は 2026-09-28 に Human が直接決定し、1〜8 の細部は 2026-09-29 に承認）](../../docs/decisions/0042-gpu-free-vram-admission.md) の推奨どおり、Model の Footprint の外に自分で VRAM を確保する仕事は `ComputeRequest(class, deployment=..., vram_bytes=...)` で要る量を申告し、Probe が見る空き VRAM から「約束したがまだ見えない量」（Load 中の Model、Admission 済みでまだ確保していない仕事）を引いた量が `vram_bytes` + Safety Headroom に足りなければ、断らずに `INSUFFICIENT_FREE_VRAM` で待ちます（`wait_seconds` を過ぎたら Retry 可の `ComputeUnavailableError`）。GPU 利用率は使いません。KV Cache だけを使う普通の Request（`vram_bytes=0`）は、常駐 Model が事前に確保した Memory を二重に数えないよう、この確認を受けません（Pressure は下の縮退の段で扱います）。VRAM を要る仕事の待ちは、後から来た同じか下の Class の VRAM を要る仕事に追い越されません。`vram_bytes` を持つ Lease はその量を予約として数え、仕事が実際に確保した分は Lease の時点の `external` を超えた分だけ吸収します（二重に数えません）。

延期したときは `paw_backend.compute` の Logger に WARNING を出し（要求量・空き・他の Workload の量・Headroom。PID や Process 名は出しません）、`ComputeScheduler(..., vram_warnings=sink)` に渡した `VramWarningSink.vram_deferred(VramDeferral)` にも伝えます。同じ種類（仕事・Class・諦めたか）の警告は `vram_warning_interval_seconds`（既定 300 秒）に 1 回までです。他の Workload の VRAM が無ければ入る Model の Load を見送ったときも同じく警告します。`status()` の `vram_waiting` と `exclusive_waiting_for_vram`、`vram.observed_free` で状態を見られます。

### 縮退と常駐（Memory Worker の Unload、CPU fallback）

`refresh()`（`serve()` が既定 5 秒ごとに呼びます）は Probe を読み、1 回に 1 段だけ進めます。Model の操作（Load は数分かかりえます）の間も Probe を読み続けるので、GPU にある他の Model（Main）の Admission は止まりません。Pressure の間は要件の順に、1. Background の Admission を止めて Background の Lease に `revoked` を立てる（Process は殺しません）、2. Memory Worker を Drain してから Unload、3. Embedding / Reranker を CPU の Copy へ移す（無ければ `IF_ROOM` のものを Unload）、4. Interactive 以外の新規 Local Request を止める、5. 新しい Request の Context を Model の最大の半分に下げる、6. Main Model の構成変更が必要なことを `needs_human` で知らせる（**自動では変えません**）。余裕が戻ると（Headroom の外にもう 1 つ Headroom 分）逆順に戻します。Pressure も縮退もないときは、常駐方針（Main は `ALWAYS`、Memory Worker・Embedding・Reranker は `IF_ROOM`）に従って Model を Load します。Model の操作が失敗した Deployment は `FAILED`（Memory を持ったままとみなす）になり、60 秒後に再試行します。`ModelControl` を渡さなければ、Scheduler は観察と Admission だけを行います。

### Exclusive

`acquire(ComputeRequest(ResourceClass.EXCLUSIVE, vram_bytes=...), wait_seconds=...)` は、新しい Local GPU の Admission を止め、走っている Local GPU の仕事が終わるのを待ち（止めません。Task の Hold と Preempt は次の「Kaggle / Full GPU Mode」）、Memory Worker → Embedding / Reranker（CPU の Copy があれば CPU へ）→ Main の順に Unload し、Probe で Workspace の Process が GPU になく要求した VRAM が空いたことを確かめてから Lease を返します。どこかで失敗すれば通常へ戻して `ExclusiveUnavailableError` です。Workspace の Model をすべて降ろしても他の Workload の VRAM のために要求量が空かないときは、何も Drain・Unload せずに通常のまま待ち（Local の仕事は続きます。Decision 0042 の 6）、空いたら上の手順に進みます。`wait_seconds` は VRAM の待ちと Drain で共有し、過ぎたら何も Unload せずに `NOT_FREED` です（Drain の後の読み取りが期限を過ぎ、他の Workload が VRAM を取っていたと分かったときは、最後の `gave_up` の警告も出します。読み取りが遅れただけのときは出しません）。`drain_seconds=` を渡すと、Drain はその始まりからその秒数まで待ち（Drain に入るたびに数え直します）、`wait_seconds` は VRAM の待ちだけに使います（Full GPU Mode が使います。#164）。`mode_change()` は次に `status().mode` が変わると立つ `asyncio.Event` を返します。Lease を返すと、`refresh()` が Model を Load し直します。Exclusive の Lease に期限はありません（走っている Job の Memory を奪わないため）。持ち主が Release しないまま失われたときは、`status().exclusive_age_seconds` で気づき、管理操作の `force_release_exclusive()` で終わらせます（Lease に `revoked` を立てて Release。PAW-037 の API で Owner / Admin に限る。Decision 0037 の 13）。

### Kaggle / Full GPU Mode（PAW-037）

[PAW-037](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/33)（`compute/full_gpu.py`、`compute/holds.py`。Migration はありません）。要件の「Kaggle / Full GPU Mode」（FIXED）の手順を Exclusive の Lease の前後に行います。要件と Decision 0037 が決めていない選択（誰が始められるか、Task の止め方、Queue 中の Task、Preempt、再開の時期、再起動のとき、API）は **[Decision 0055（Approved）](../../docs/decisions/0055-kaggle-full-gpu-mode.md)** にまとめ、実装はその推奨どおりです。

- `FullGpuMode(scheduler, PostgresTaskHolds(task_service, task_queue), authorizer)` を Backend のプロセスに 1 つ置き（Scheduler と同じプロセス。Decision 0037 の 1）、`serve(stop)`（既定 5 秒ごとの `tick()`）を Scheduler の `serve` と並べて動かします。
- **`start(principal, *, vram_bytes=None, drain_seconds=None, preempt=False)`**: Capability `admin.compute.full_gpu`（Owner / Admin。委任不可、Audit `REQUIRED`）を `Authorizer` で判定し、拒否なら `FullGpuPermissionDeniedError`（何も変えません）。許可なら、0. 他の Workload が VRAM を持っていて Model をすべて降ろしても空かない間は、Scheduler が通常のまま待ち（Decision 0042 の 6）、その間は Task を Hold せず、Drain の時間も数えず、Preempt もしません（#164）。Drain の間に他の Workload が VRAM を取って Scheduler が通常へ戻ったときは、それまでに Hold した Task を再開し（Main は GPU にあります）、次の Drain でまた Hold します。1. Scheduler の Exclusive の Request が新しい Local GPU の Admission を止め（Cloud が許された仕事は Cloud へ、CPU の Copy は動き続けます）、2. / 3. Local GPU の Lease を持つ・待つ仕事の Task（`ComputeRequest.task_id`。`HybridRuntime` が Node の Task を渡します）を **Hold** します: Policy の Actor で `wait`（`wait_reason = resource`、理由 `Kaggle / Full GPU Mode`）。Orchestrator は新しい Node を始めず、走っている Node は終わるまで走ります（Drain）。Queue 中の Task は Queue に置いたままで、Node が Local GPU を求めた時点で Hold します（Mode の間も `tick()` が確認します）。4. 〜 7. Scheduler が走っている仕事の終わりを Drain の始まりから `drain_seconds`（既定 600 秒）まで待ち、Memory Worker → Embedding / Reranker（CPU の Copy へ）→ Main の順に Unload し、Probe で解放を確かめます。`preempt=True` なら、Drain の時間が過ぎた時点で残りの Local GPU の Lease に `revoked` を立て（`revoke_local_gpu()`。Local の呼び出しは Cancel され、Node は `ComputeUnavailable`（Retry 可）。Process は殺しません）、さらに 60 秒待ちます。8. Lease を `FullGpuMode` が持ち、状態は `on` です。失敗すれば（`ExclusiveUnavailableError`）Scheduler は通常へ戻り、Hold した Task は次の `tick()` で再開します。`vram_bytes` の既定は「GPU − Safety Headroom − 他の Workload の使用量」です。
- **`end(principal)`**: 同じ認可の後、Lease を返します。Scheduler の `refresh()` が Main → Memory Worker → Embedding / Reranker の順に Load し直し、`tick()` は Main が GPU に戻ってから Hold した Task を再開します（Policy の Actor で `unblock`、同じ Transaction で最後の Queue Entry と同じ Priority の Entry を足す。Worker がまだ Entry を持っていれば足さない）。900 秒戻らなければ `status().needs_human` を立て、Task は待たせたままにします。Main の Deployment が構成に 1 つもなければ、Main は戻らないものとして再開しません。`end` の最後の Hold の確認で Task Store が一時的に失敗した Task と、その確認の間に断られた Task は、Main が戻るまでの `tick()` が Hold します（Main が戻っていれば Hold しません）。
- Hold した Task は Task の履歴（最後の `wait` の Event が Policy の Actor で上の理由）から見つけます。人や他の規則が `waiting` にした Task は再開しません。Backend が再起動すると Full GPU Mode は解除され（状態はプロセス内）、前のプロセスが Hold した Task は新しいプロセスの `tick()` が Main の復帰後に再開します。900 秒の期限は新しいプロセスの最初の `tick()` から数え、過ぎたときに Hold した Task が残っていれば `needs_human` を立て、残っていなければ `off` にします（`TaskHolds.any_held()`）。
- `status()`: 状態（`off` / `starting` / `on` / `resuming`）、このプロセスが Hold した Task の数、Preempt したか、`on` の秒数、最後の失敗、`needs_human`。Task の ID や PID は出しません。
- 同時に 1 つだけで、`starting` / `on` の間の `start`、`on` でないときの `end` は `FullGpuModeStateError` です。Raw Conversation と Pending Observation は GPU なしで保存され、Memory Worker の Job は延期されて Memory Worker の復帰後に走ります（Decision 0018）。

### Local / Cloud の振り分けと、他の領域との接続

- `HybridRuntime(scheduler, local_runtime, deployment="main", cloud=cloud_runtime, cloud_policy=policy)` を Orchestrator の `runtimes` に渡すと、Node ごとに Lease を取ってから Local の Model で走らせます。Local に入れず、`CloudPolicy.allows(assignment)` が許すときは Cloud の Runtime で走らせます（Policy が Task の Permission・Quota・依存を判断します。Policy が無ければ Cloud へは回しません）。Local で待てる上限を超えると Node は `ComputeUnavailable`（Retry 可）で失敗します。Local の Lease を持っていた秒数は Task の Budget の `GPU_SECONDS` に計上します（Local の Runtime が例外を投げた・Cancel されたときも計上し、そのときは Runtime の例外の方を伝えます）。Task の `GPU_SECONDS` が残っていなければ Local では始めず、同じ Task の Local の呼び出しが同時に走っているときはそれらが合わせて使った秒数を残りから引き、残りを使い切った時点で走っているものをすべて Cancel します（どちらも `NodeStopped(BUDGET_EXCEEDED)`。遅い呼び出しや並列の呼び出しで上限を超え続けないため。同じプロセス内の `HybridRuntime` の間で共有します）。Cancel しても止まらない Local の Runtime は、止まるまで Lease を持ったままにし、その GPU の容量を他へ渡しません（その待ちがもう一度 Cancel されても同じ）。止まるまでに使った秒数も Meter に数え、止まったときに計上します。そのころには Orchestrator が Node の Attempt を閉じて Node の Budget が計上を断るので、`late_gpu_charge=TrackerLateGpuCharge(budget_tracker)` を渡すと Task の Budget へ直接（Attempt と Run の Fence なしに、実際に使った時間として）計上します。渡さなければその秒数は Log に残るだけです。`usage=PostgresLocalUsage(database)`（`compute/usage.py`、Decision 0077）を渡すと、Local の実行ごとに、終わったときに `local_usage` へ 1 行（Task とその作成者、`local_gpu` / `local_cpu`、計上した秒数、その間に Local の Runtime が Budget へ報告した `TOKENS`）を書き、止まらなかった呼び出しの遅れた秒数は止まったときに回数 0 の行で足します。書けなかったときは例外の Class 名を Log に残すだけで、Node の結果は変えません。Background の Class で使うときは、VRAM pressure で Lease が `revoked` になると Local の呼び出しを Cancel し、`ComputeUnavailable`（Retry 可）で終えます。`CloudPolicy` は Cloud で走らせる直前にもう一度尋ね（待つ間に Permission や Quota が変わりうるため）、Policy が例外を投げたときは Local に留めます。
- **Model の Server の OOM Kill（Issue #251、[Decision 0092](../../docs/decisions/0092-runtime-oom-kill-detection.md) の 3）**: Local の Runtime が `ConnectionError`（Adapter の `SERVER_UNAVAILABLE`。Server に繋がらない）で失敗したとき、`HybridRuntime` は Scheduler に `model_server_oom_killed(deployment, since=<Lease の granted_at>)` を尋ね、その Lease の後に Deployment の Unit が `Result=oom-kill` で終わっていれば、Node を `AgentOutOfMemory`（固定の文 `out_of_memory`、`escalate` なし。Decision 0083 の 4 の表）で終えます。Unit がまだ `active` なら Scheduler が最大 10 秒読み直すので、その Node の失敗は最大 10 秒遅れます。読めない・別の結果で終わった・`unit` のない Deployment は `ConnectionError` のままです。同じ Kill で同時に走っていた Node は、それぞれ `AgentOutOfMemory` になります（`agent_incidents` に Node の数だけ入ります）。Cloud の経路の失敗は尋ねません。
- **Placement の記録（Issue #133、Decision 0037 の 14、提案は Decision 0048）**: `HybridRuntime` は、Node をどこで走らせるか（`local_gpu` / `local_cpu` / `cloud`）と Agent・Model を、走らせる**前に** `assignment.placement.record(...)` で記録します。Local は Ladder の Label と `local_model`（既定は Deployment 名）、Cloud は `cloud_agent` と `cloud_model`（`cloud=` を渡すときは必須）です。Orchestrator はこれを Node の Attempt の行に書き、Cloud のときは同じ Transaction で `audit_events` に外部送信の行を足します（[DAG Agent Orchestrator](#dag-agent-orchestrator) の「Placement」）。記録できない Node はそこで走らせません（`ComputeUnavailable`、Retry 可。Cloud へは何も送りません）。`placement` の無い Assignment（Planner の呼び出しなど、記録する行がない）は Cloud へ回さず、Local では記録なしで走らせます。Local では GPU の時間の残り（Budget）を確かめてから記録します（始められない Node を「Local で走った」と残さない）。選んだ Runtime には記録済みの `placement` を渡すので、その Runtime が同じ場所・Agent・Model を記録し直しても拒否されません（違う Placement は `InvalidOrchestratorArgumentError`）。記録し直すときも試行がまだ動けるか（`ensure_active`: 見捨てた試行、止まった・置き換わった・終わった Run は `NodeStopped`）を毎回確かめるので、Cancel を無視して試行より長く生きた Runtime は送れません。
- `ScheduledMemoryWorker` は Memory Worker（PAW-041）を包み、Background の Lease が取れないとき（Unload 中、縮退中、Exclusive）は `WorkerUnavailableError` を投げます。Consolidator はこれを失敗に数えずに延期します（Decision 0018）。走っている Job の Lease が `revoked` になったとき（VRAM pressure、Unload の前）も Job を Cancel して `WorkerUnavailableError` で延期し、縮退の次の段を止めません（Cancel しても止まらない Job は止まるまで Lease を持ったまま）。`PlacedEmbedder` の GPU の呼び出しも、Lease が `revoked` になると（CPU へ移す・Unload する段の前）Cancel して `ComputeUnavailableError` で終え、Retrieval は縮退します。
- `PlacedEmbedder` は Embedding Model の GPU と CPU の Copy を包み、Scheduler が置いた方を使います（取れなければ `ComputeUnavailableError` で、Retrieval は Degrade します。Decision 0019）。

### 組み立て（例）

本番は Python で組み立てず、設定 File の `[compute]` が同じものを組み立てます（[本番の組み立て](#本番の組み立てpaw_runtime_config_filedecision-0093)、Decision 0093）。下は Test と GPU の Smoke の形です。

```python
from paw_backend.compute import (
    CommandModelControl,
    ComputeConfig,
    ComputeScheduler,
    DeploymentCommands,
    DeploymentSpec,
    DeploymentState,
    HybridRuntime,
    ModelRole,
    NvidiaSmiProbe,
    ResidencyPolicy,
)

GIB = 1024**3
main = DeploymentSpec(
    name="main",
    role=ModelRole.MAIN,
    weights_bytes=40 * GIB,
    kv_pool_bytes=20 * GIB,
    runtime_bytes=4 * GIB,
    workspace_bytes=2 * GIB,
    kv_bytes_per_token=160 * 1024,
    max_sequences=16,
    max_context_tokens=65_536,
    residency=ResidencyPolicy.ALWAYS,
    initial=DeploymentState.GPU,
)
control = CommandModelControl(
    {
        "main": DeploymentCommands(
            gpu=("/usr/bin/systemctl", "start", "paw-llm-main.service"),
            unload=("/usr/bin/systemctl", "stop", "paw-llm-main.service"),
            # Unit の cgroup の全 Process（MainPID だけでは足りません）。止まった
            # Unit には cgroup が無いので cat ではなく paw-unit-pids（Decision 0093）。
            pids=("/usr/local/lib/paw/paw-unit-pids", "paw-llm-main.service"),
            # vLLM の KV の使用率（Decision 0076 の 3）。paw-llm-main.service の
            # --port 18080 と同じ Port。
            metrics_url="http://127.0.0.1:18080/metrics",
            # OOM Killer で終わったかを読む Unit（Decision 0092 の 1）。
            unit="paw-llm-main.service",
        ),
    }
)
scheduler = ComputeScheduler(
    ComputeConfig(deployments=(main,)), NvidiaSmiProbe(), control=control
)
runtime = HybridRuntime(
    scheduler,
    local_runtime,
    deployment="main",
    local_model="Qwen3.8-27B-FP8",
    cloud=codex_runtime,
    cloud_policy=policy,
    cloud_agent="codex",
    cloud_model="gpt-5-codex",
)
# Orchestrator(..., runtimes={"local": runtime, ...}) と、別の Task で scheduler.serve(stop)
```

### Application への組み込み（Issue #165、Decision 0058、Approved）

要件と Decision 0037 / 0042 / 0055 が決めていない選択（有効にする方法、警告の Sink、HTTP の経路の非同期の開始・取りやめ・認可・応答の形、Local の Runtime の配線、終了時）は **[Decision 0058（Approved）](../../docs/decisions/0058-compute-scheduler-application-wiring.md)** にまとめ、実装はその推奨どおりです。

- **有効にする**: `create_app(settings, compute=ComputeSetup(ComputeConfig(...), NvidiaSmiProbe(), control=CommandModelControl(...)))`。渡したときだけ `app.state.compute` に Scheduler（プロセスに 1 つ）ができ、Lifespan が `scheduler.serve`（既定 5 秒ごと、`refresh_seconds`）を動かします。Database があれば `FullGpuMode(scheduler, PostgresTaskHolds(...), authorizer)` も作って `serve` を動かします（Database がなければ Scheduler だけ）。環境変数はありません（`ModelControl` の Command を設定から読む形式と保護は Runtime の Adapter の Issue で決めます）。
- **Local の Runtime**: `create_app(..., compute=..., local_runtimes={"local": LocalRuntime(runtime, deployment="main", local_model="...")}, orchestrator_config=...)`。組み立て（`build_task_execution`）が `HybridRuntime(scheduler, runtime, deployment=..., late_gpu_charge=TrackerLateGpuCharge(budget), usage=PostgresLocalUsage(database))` で包み、`agent_runtimes` と同じ Label の集合に入れます（重複は `TypeError`）。`CloudPolicy` は渡しません（Decision 0037 の 14）。`local_runtimes` は `compute`・Database・`orchestrator_config` がないと `TypeError` です。
- **VRAM の警告の Sink**（Decision 0042 の 6）: `RecentVramWarnings` が最新 50 件（`kept_vram_warnings`）をプロセス内に持ち、下の `GET` に出します。Log は Scheduler 自身が出します。DB・Audit・Event Bus には書きません（System Health（PAW-066）ができたらその Event に差し替えます）。
- **HTTP の経路** `/api/v1/admin/compute/full-gpu`（3 つとも `admin.compute.full_gpu`: Owner / Admin、委任不可、Audit 必須。Step-up なし）:
  - `GET`: 状態（`off` / `starting` / `on` / `resuming`）、`start_pending`、`held_tasks`、`preempted`、`on_seconds`、`last_failure`、`needs_human`、`gpu`（Scheduler の `mode`、`probe_ok`、VRAM の Byte 数、`vram_waiting`、`exclusive_waiting_for_vram`）、`vram_warnings`、`vram_warnings_total`。Task の ID・PID・Model の名前は出しません。
  - `POST`（Body は任意: `preempt`、`drain_seconds`、`vram_bytes`）: 開始を Background で始めて `202`。済んだかは `GET` の `state`（`on`）か `last_failure` で見ます。開始の途中・`on` の間は `409`（`full_gpu_mode_state`）。
  - `DELETE`: `on` なら終える（Model が戻り、Main が戻ってから Hold した Task が再開）。開始の途中なら開始を取りやめます（Scheduler は通常へ戻り、Hold した Task は再開）。どちらでもなければ `409`。
  - Scheduler か Database がない構成は `503`（`compute_not_configured`）。開始と終了は `FullGpuMode` 自身も同じ Capability を判定するので、Audit の行は 1 回の操作で 2 つです。`GET` も読むたびに Audit に残ります。
- **終了時**: 開始の途中なら取りやめます。Full GPU Mode が `resuming` なら（開始を取りやめた後、`DELETE` や失敗の後、終えた直後）、`serve` の Loop を止める前に、Unload された Model を Load し直して Hold した Task を再開します（Scheduler の `refresh()` と Full GPU Mode の `tick()` を、Full GPU Mode が `off` になるまで繰り返す。`PAW_SHUTDOWN_TIMEOUT_SECONDS` まで。間に合わなければ WARNING を出し、残りは次のプロセスが行います。Codex review #168）。その後で Loop を止めます。`on` のままなら Full GPU Mode はプロセスとともに終わります（Decision 0055 の 7）。
- **起動時**: 前のプロセスが Hold した Task は、Main の状態が `gpu` であることに加えて、GPU にあるという肯定的な証拠があってから再開します。証拠とは、最後の読み取りで Main の Process が GPU に見えたこと、またはその後にこの Scheduler が Main を GPU に置いたことです（`DeploymentStatus.observed_on_gpu` が `True`）。設定の `initial=gpu` だけでは再開しません。Process を尋ねられないときも再開しません。Scheduler は、状態が `gpu` なのに Runtime が「Process はない」と答えた Model を `unloaded` に改め（WARNING。Lease がある間は改めない）、常駐させる Model は空きがあれば Load し直します（Decision 0055 の 7）。
- UI（Design Canvas に従う）は別の Issue です。

### Model の Runtime の起動（ホストのメモリと JIT のビルド。Issue #182）

2026-09-30 に、vLLM の最初の Load が `ninja` の既定の並列数で FlashInfer の JIT を走らせ（`cicc` 27 個、約 75 GiB）、ホストの RAM が尽きてマシンが再起動しました。[Decision 0039](../../docs/decisions/0039-compute-scheduler-calibration.md) の 4（Approved）に従い、値は [Decision 0072](../../docs/decisions/0072-runtime-jit-host-memory-guard.md)（Approved）のとおりです。

- `CommandModelControl` は GPU の Runtime を起動する（`gpu` の Command）前に `MemAvailable` を読み、`min_host_available_bytes`（既定 40 GiB = Runtime の Unit の `MemoryMax=32G` + ホストに残す 8 GiB。0 で確認しない）未満、または読めないときは何も実行せず、WARNING（Deployment 名と MiB の値）を出して `HostMemoryLowError`（`host_memory_low`。`ModelControlError` の一種）で失敗します。Scheduler はほかの失敗した Load と同じく `FAILED` にし、60 秒後に再試行します。Unload と CPU の Copy は確かめません。
- Command は `MAX_JOBS=4` / `FLASHINFER_NVCC_THREADS=1` つきで実行します（`SubprocessRunner(extra_env=...)`。Backend 自身の環境は渡しません）。systemd の Unit はこれを継がないので、Unit に `Environment=` で書きます。例は [`deploy/systemd/paw-llm-main.service`](deploy/systemd/paw-llm-main.service)（`ExecStartPre` の同じ確認、`MemoryMax=`、pip の CUDA wheel の `libcudart` / `libcublas` のリンクの手順）で、手順は [`docs/DEPLOYMENT_UPDATE.md`](../../docs/DEPLOYMENT_UPDATE.md) の「Model runtime start」です。
- Load / Unload の 1 Command の上限は既定 900 秒（Decision 0039 の 2。HDD からの最初の Load が 412 秒）で、`timeout=` は 1,800 秒まで設定できます（Probe の Command は 600 秒まで）。

### 確認用の Command（読み取りだけ）

```bash
python -m paw_backend.cli compute-status            # JSON: total / used / headroom / available / 利用率 / Process の数
python -m paw_backend.cli compute-status --headroom-min-mib 8192 --headroom-fraction 0.1
```

同じ Probe で GPU を読み、Scheduler が数える値を出します。Process の PID や名前は出しません（他の User の Process でありうるため）。DB に接続せず、何も変えません。終了コードは `0` 成功、`1` 引数の誤り、`2` GPU を読めない。

### 制限と未確認の点

- 状態はプロセス内にあり（Decision 0037 の 1）、Scheduler を使う Worker を別プロセスで複数動かすと同じ GPU を二重に数えます。V1 では 1 プロセスに集めます。
- 数値はすべて実測に基づかない暫定値です。Model と Runtime が決まったら Benchmark で見直します。Model の Footprint は Admin が与え、Scheduler は測りません。
- 実際の Runtime（vLLM / SGLang など）の KV 使用率の取得、Runtime の Adapter、`ComputeSetup` を設定から組み立てること、Full GPU Mode の UI、Memory Worker と Embedder の Scheduler への配線、System Health の表示（PAW-066）は含みません（Application への組み込みと HTTP の経路は Issue #165）。
- Background の停止は協調的（`revoked`）で、仕事がそれを無視すると VRAM は戻りません。
- Cloud へ回した Node の Placement は、Issue #133 で Orchestrator の記録（Node の Attempt の行）と `audit_events` に残るようになりました。Decision 0037 の 14 は「この記録ができるまで **`CloudPolicy` を注入しない**」と決めており、その記録の方式は Decision 0048（Approved）で決めました。本番の組み立て（Codex / Claude の Cloud Runtime、Task の Permission・Quota を判断する `CloudPolicy` の実装、それらを Orchestrator に渡す Wiring）ができるまで、`CloudPolicy` は注入しません。
- `NvidiaSmiProbe` は `nvidia-smi` を PATH から探さず、絶対 Path（既定 `/usr/bin/nvidia-smi`、`executable=` で変更）で実行します。
- 管理する GPU は `gpu_index` の 1 枚です。MIG は使いません。
- Probe が読む GPU 利用率（`utilization_percent`）は `status()` に出すだけで、Admission にも縮退にも使いません（Decision 0042 の Human の決定。追加の安全確認には観測した空き VRAM だけを使います）。
- `vram_bytes` は呼び出し側の申告で、Scheduler は測りません。KV Cache を事前に確保しない Runtime では、Footprint の内側の Request は外の Workload に先に Memory を取られうるので、そうした Runtime を使うときは Decision 0042 を見直します。

### Test

`apps/backend/tests/test_compute_*.py` と `compute_support.py`（Fake の Probe と Fake の `ModelControl`。Fake の Model を GPU に置くと Fake の Probe の使用量が増え、Unload すると減ります）。DB を使うのは `test_compute_full_gpu_holds.py` と `test_compute_app_holds.py`（`PAW_TEST_DATABASE_URL` がないと Skip）だけです。`test_compute_probe.py`（2 つの Command の固定、GPU を変える Option がないこと、Parse）、`test_compute_accounting.py`（勘定と KV の純粋関数、ランダムな Property Test）、`test_compute_config.py`（設定の検査と `CommandModelControl`。Runner は記録するだけで何も実行しません）、`test_compute_host.py`（Issue #182: `MemAvailable` の読み取り、足りない・読めないときに起動しないこと、JIT の環境変数、Load の上限 900 秒と検証の上限）、`test_compute_scheduler.py`（Admission・Class・待ち行列・Probe の鮮度・Hybrid）、`test_compute_kv_growth.py`（Decision 0076 の 3: `resize` の伸び縮み、取り分と `kv_safety` を超える伸びを待たせないこと、新しい Request が上限で待ち縮みで通ること、下の Class を取り分までとして数えること、`CONTEXT_TOO_LONG`）、`test_compute_metrics.py`（`/metrics` の Parse と読み取り。Fake の Server）、`test_compute_unit_end.py`（Decision 0092 の 1・2: `systemctl show` の厳密な読み取り、Unit を読む 3 つの時点、`InvocationID` で 1 回だけ数えること、1 時間の窓と 64 件、問い合わせの 10 秒の読み直し）、`test_compute_relief.py`（縮退の各段・Drain・復帰・常駐）、`test_compute_exclusive.py`、`test_compute_free_vram.py`（Decision 0042: 空き VRAM による延期、二重に数えないこと、追い越し、警告と頻度、Exclusive の待ち）、`test_compute_runtimes.py`（`HybridRuntime`・`ScheduledMemoryWorker`・`PlacedEmbedder`）、`test_compute_runtime_oom.py`（Decision 0092 の 3: `ConnectionError` を `AgentOutOfMemory` に直すこと、10 秒の読み直し、Lease の前の終わり、Cloud の経路）、`test_compute_cli.py`、`test_compute_full_gpu.py`（Full GPU Mode: 認可と Audit、Hold と Drain、Preempt、Unload と確認、終了後の Reload と再開。Task の保存は Fake）、`test_compute_full_gpu_holds.py`（実 PostgreSQL の `PostgresTaskHolds`: Hold、Hold した Task の見分け、再開と Queue、End to End）。`test_compute_app.py`（Issue #165: Lifespan での起動と停止、Database がない構成、`local_runtimes` の配線、警告の Sink、HTTP の経路の認可・非同期の開始・取りやめ・失敗・Body の検査、終了時に開始を取りやめて Model を戻すことと、その待ちの上限）、`test_compute_app_holds.py`（実 PostgreSQL: HTTP で始めて Task が Hold され、終えて再開する）。時間は注入した Clock で動かします。
実 GPU を読む Test は `RealProbeTest` の 1 つだけで、`PAW_TEST_REAL_GPU_PROBE=1` のときだけ動き（CI では Skip）、2 つの読み取りの Query だけを実行します。

## System Health / Observability

[PAW-066](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/52) の Backend です（`paw_backend/health/`）。方針は [Decision 0059](../../docs/decisions/0059-system-health-observability.md)（Approved）です。通知（Notification Center）と UI（PAW-067）はまだありません。

### Component

Component ごとに Source が 1 つあり、読むだけです。返すのは Notification Policy の Severity（`info` / `warning` / `error` / `critical`）、閉じた Status（`ok`、`degraded`、`failing`、`stale`、`unavailable`、`not_configured`、`never_ran`、`check_failed`）、理由の Code、数値だけで、依存先の Message、Path、URL、User の文、PID は返しません。閾値は `health/limits.py` です。

| Component | 内容 |
| --- | --- |
| `database` | `SELECT 1` と所要時間。応答しなければ `critical` |
| `compute` | Compute Scheduler の `status()`（VRAM、Utilization、Lease と待ち、Relief、Model ごとの状態）と Full GPU Mode。`create_app(compute=ComputeSetup(...))` が作る Application の Scheduler（#165、`app.state.compute.scheduler`）を読み、Lifespan が Full GPU Mode を動かしている間はその状態も読む。なければ `PAW_HEALTH_GPU_PROBE` の Probe、どちらもなければ `not_configured` |
| `task_queue` | 全 User の Task の状態別の数、直近 1 時間・1 日の失敗（`task_events` の `fail`。Retry された Task も失敗ごとに数える）、直近 1 時間の Retry と Loop（同じ失敗の Signature の繰り返し。検知器と同じく保存された Window の中で数え、その最後の失敗が直近 1 時間にあるもの）、直近 1 時間・1 日の Agent の OOM（`oom_last_hour` / `oom_last_day`）と Escalation（`escalations_last_hour` / `escalations_last_day`）。OOM は 1 件で `warning`、3 件以上で `error`（「OOM連発」）、Escalation は 1 件以上で `warning`（それだけでは `error` にしない）。下の「Agent の OOM と Escalation」 |
| `memory_worker` | Memory の Consolidation Queue の待ち、Worker に届かず延期された Job（`worker_unavailable`）、期限の切れた Lease、Dead letter（後の 3 つはどれも `WARNING`） |
| `connections` | Codex / Claude の接続の状態・有効・最後の確認・実行中の呼び出し（Credential と Handle は読まない） |
| `connection_reaper` | `AbandonedCallReaper.stats`（Cycle の数、片付けた行、連続の失敗、最後の Error の型） |
| `recovery_backup`、`memory_projection`、`audit_retention` | 各 Job が `audit_events` に書く Run の行から、最後の Run、最後の成功からの時間（DB の時計）、連続の失敗 |

Check は並行に走り、1 つが 5 秒を超える・例外を出すと、その Component だけ `check_failed`（`warning`）になります。Report は 10 秒使い回し、`audit_events` を読む 3 つの Job は 300 秒に 1 回だけ読みます。

### 時系列と Event

DB があれば、Lifespan の Loop が `PAW_HEALTH_SAMPLE_INTERVAL_SECONDS` の Interval ごと（最初は起動の 1 Interval 後）に Report を作り、数値と各 Component の Severity の段階（0〜3）を `health_metric_samples` に入れます（DB の時計の枠に揃え、同じ枠には 1 回だけ）。20 Cycle ごとに、24 時間より古い生の行を 1 分、7 日より古い 1 分を 5 分、30 日より古い 5 分を 1 時間の集計（件数・合計・最小・最大）へ移し、`PAW_HEALTH_RETENTION_DAYS` より古い 1 時間の集計と Event を消します。移す行の削除と Merge は 1 文なので、Process が複数でも 1 つの Sample は 1 回だけ数えます。

Component の Severity が前の Event と変わったときだけ `health_events` に 1 行を残します（集約しない。Advisory Lock の中で「最後の Event と違い、それより古くないときだけ」入れる。別の Process が同じ停止とその終わりを先に記録した後に届いた古い変化は捨て、2 度目の停止を作らない）。PostgreSQL に書けなかった間の Report は Process の中に残し（最大 100）、書けるようになってから Report の時刻で順に記録します（PostgreSQL の停止も残る）。

### Agent の OOM と Escalation

Issue [#183](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/183)。方針は [Decision 0071](../../docs/decisions/0071-agent-oom-and-escalation-records.md)（Approved）です。

- Agent の Runtime（Adapter）は、Model の Server が GPU の Memory 不足（CUDA OOM）を返したとき、または Process が Memory 不足で落とされた（Kernel の OOM Killer）ときに、`NodeOutcome.failed("AgentOutOfMemory")` を返します（`orchestrator.errors.AGENT_OUT_OF_MEMORY`。Runtime が名乗れる閉じた Error Class の一覧に加えた）。Runtime が Python の `MemoryError` を上げた場合も OOM として数えます（`OUT_OF_MEMORY_CLASSES`）。
- Orchestrator は、Node の失敗を記録する Transaction（`DagStore.fail_node`）の中で、OOM の Class なら `agent_incidents` に `out_of_memory` を、次の手が `escalate` なら `escalation` を 1 行ずつ入れます。古い Epoch・Attempt の報告は拒まれ、何も残しません。Planner（Node がない）の OOM は `DagStore.record_incident` で別に残します（失敗しても Log だけで、Run は止めない）。
- `agent_incidents` は種類と DB の時刻と、Migration `0189` からは Task（`task_id`。使用状況の集計が User の Escalation した Task を数えるため。Decision 0077。それより前の行は NULL）を持ち、Node・Agent・文は持ちません（失敗した試行そのものは `agent_dag_node_attempts` の `error_class` に残る）。集約せず、`PAW_HEALTH_RETENTION_DAYS` を過ぎた行は時系列の Roll-up と一緒に消します。
- 実際の Runtime の Adapter（vLLM / Codex CLI など）が OOM を見分ける実装は、まだありません（Adapter と同じ Issue で作る）。

### Endpoint と権限

| Endpoint | Capability | 内容 |
| --- | --- | --- |
| `GET /api/v1/system/health/summary` | `system_health.summary.read`（User・Admin・Owner） | 全体の Severity と `connections.codex` / `connections.claude` の `available` / `unavailable` だけ |
| `GET /api/v1/system/health` | `admin.system_health.view`（Admin・Owner） | 全 Component の Severity・Status・理由・数値・部分（Model、接続、GPU） |
| `GET /api/v1/system/health/metrics/{name}` | 同上 | 1 つの Metric（例 `compute.vram_used_bytes`、`task_queue.queued`）の時系列。`since` / `until`（UTC Offset 必須、既定は直近 24 時間、最長 400 日）と `step_seconds`（10〜86400）。最大 1,000 点に集約し、各点は `count`・`mean`・`min`・`max` |
| `GET /api/v1/system/health/events` | 同上 | Severity の変化（新しい順、`since` の既定は 30 日前、`limit` 1〜500） |

2 つの Capability は委任不可で、読み取り専用の許可リストにあります（許可は Audit に残さず、拒否だけ残す）。DB がなければ時系列と Event は 503 です。

### Database と権限

Migration `0066` が `health_metric_samples`（Application の Role に SELECT / INSERT / UPDATE / DELETE）と `health_events`（SELECT / INSERT / DELETE。更新はできない）を作り、`connection_usage (started_at) WHERE status = 'in_flight'` の部分 Index（#52 の Comment。Reaper と `connections` が使う）、`task_events (created_at) WHERE command IN ('retry', 'fail')` の部分 Index と `loop_failure_signatures (created_at)` の Index（`task_queue` の失敗・Retry・Loop）、`tasks (state)` の実行中の Task の部分 Index と `tasks (updated_at)` の完了・取消の Task の部分 Index（`task_queue` の状態別の数。終わって久しい Task を読まない）を加えます。Source が読むのは Application の Role が既に読める Table だけです。

Migration `0183`（Issue #183）が `agent_incidents`（`kind` は `out_of_memory` / `escalation`、`occurred_at`。Application の Role に SELECT / INSERT / DELETE。更新はできない）と `ix_agent_incidents_occurred_at` を作ります。Migration `0189`（Issue #187）が `task_id`（`tasks` への外部 Key）と `ix_agent_incidents_task_id` を足します。

### 制限と未確認の点

- 通知（Notification Center、Rule）、SSE / WebSocket の Event、UI は後の Issue です。
- OOM を報告する実際の Runtime の Adapter はまだありません（今は Test の Runtime だけが報告する）。
- `memory_worker` の Dead letter の数は Table を走査します（Index を足していない）。
- 実 GPU と実際の Timer（Backup、Projection、Audit retention）を使った確認はしていません（Test は Fake と PostgreSQL）。

## Repository Registration / Per-user Checkout

[PAW-027](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/24)（Revision `0027`）で実装しました。要件は「Project / Repository registration and per-user checkout」と
[Decision 0004](../../docs/decisions/0004-rbac-capability-and-audit-policy.md)・[Decision 0006](../../docs/decisions/0006-tool-broker-policy.md) の 8（どちらも承認済み）に従い、
要件が決めていない選択（Checkout の置き場所、Linux Account との対応、既存 Repository の検証、削除の意味など）は
[Decision 0017](../../docs/decisions/0017-repository-registration-policy.md)（承認済み）にまとめています。
**Decision 0017 は 2026-09-26 に Human が承認しました**（第 11 点の Scope を作るときの Root の再確認を含む）。上限・Timeout・探索の上限・Path の Byte 数などの数値は暫定値として承認されました（設定・定数で変えられます。Path の長さは DB の CHECK 制約にも書かれているため、変えるには新しい Migration が要ります）。User ごとに Linux User として git を実行する仕組み（SSH 経由）は、別 Issue [#105](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/105)、`GitRunner` の実装（`SshGitRunner`）とその方針は [Decision 0029](../../docs/decisions/0029-per-user-git-runner-ssh.md)（2026-09-27 承認）です。
**HTTP の Endpoint はありません**（Session は PAW-022）。`RepositoryService` は、認証済みの `Principal` を受け取り、`Authorizer` で判定します。
**GitHub の認証（`gh auth`）は PAW-028 で実装しました**（`GitHubGateway` の継ぎ目。下の「GitHub User Connection」を参照）。

Project の **Repository** は論理的な共有の記録で、User や Agent が編集するのは、その User の Linux Account の中にある **Checkout**（作業コピー）です。
複数の User が 1 つの Working Tree を編集することはありません。

| ファイル | 内容 |
| --- | --- |
| `models.py`、`records.py`、`errors.py`、`limits.py` | Table の Model（`repositories`、`repository_remotes`、`repository_checkouts`）、返す値、型付きの Error、上限 |
| `validation.py` | 引数の検証（DB を使わない純粋関数。名前、Branch、Path、URL、ACL の権限） |
| `paths.py` | Path の安全性（Linux Account、Checkout の Path、既存 Repository の検査、`O_NOFOLLOW` での Directory 作成） |
| `accounts.py` | Workspace の User から Linux Account への対応（`LoginNameAccountDirectory`。継ぎ目は `AccountDirectory`）。最小の uid は `RepositoryPolicy.min_uid` だけ（Directory に別の値はない）。Directory と Service の Policy が食い違うと、Service の構築が `ValueError` |
| `git.py` | git の実行（許可リストの環境、Hook 無効、Timeout、出力の上限、Shell なし）と、必要な操作（`inspect`、`clone`、`init`、`add_origin`）。`SubprocessGitRunner` と `ssh.py` の `SshGitRunner` が共有する Process 実行（`run_subprocess`）もここにある |
| `ssh.py` | `GitRunner` のもう 1 つの実装 `SshGitRunner`（Issue #105、[Decision 0029](../../docs/decisions/0029-per-user-git-runner-ssh.md)、承認済み）。User ごとの専用鍵で `ssh <linux user>@127.0.0.1` へ接続し、Forced Command の Wrapper（[`deploy/ssh-git-wrapper/`](deploy/ssh-git-wrapper/)、Issue #134）に決まった形式（`build_remote_command`）で委ねる。鍵の在り処は `SshKeyDirectory`（継ぎ目。既定は `TemplateSshKeyDirectory`） |
| `github.py` | GitHub の指定の解析、origin URL の登録形式、`GitHubGateway`（PAW-028 の継ぎ目。既定は拒否） |
| `policy.py` | 設定（`PAW_REPOSITORY_*`）を検証した値 `RepositoryPolicy` |
| `store.py`、`transaction.py`、`service.py` | SQL（1 文 1 関数）、Lock Timeout 付きの Transaction、`RepositoryService` |

### Table

| Table | 内容 |
| --- | --- |
| `repositories` | Repository 1 件。`project_id`（→ `projects`）、`name`（安全な名前、100 文字まで。**Project の中で大文字小文字を区別せず一意**）、`default_branch`、`source`（`github_clone` / `existing_path` / `new_local` / `new_github`）、`acl_allowed`（`NULL` は `inherit`。それ以外は `read` / `write` / `agent` の部分集合で、Project の Role を**狭める**だけ）、`created_by`、時刻。`(id, project_id)` は一意（子の Table が組で参照する）。`removed_at` / `removed_by`（Migration `0364`、[Decision 0107](../../docs/decisions/0107-remove-repository-from-project.md)）: Project から外した時刻と人。外しても行は残し（過去の Task・PR・Memory・Audit が名前を引く）、名前の一意は**今登録している物の中だけ**（`WHERE removed_at IS NULL` の部分 Index）。`removed_by` は `removed_at` があるときだけ |
| `repository_remotes` | Repository を表す `https` の URL（Tool Broker の URL と Repository の対応、Decision 0006 の 8(d) が求める登録）。`(repository_id, url)` が主キー、**`(project_id, url)` は一意**（1 つの URL は Project の 1 つの Repository を表す）。URL は `tools.scope.normalise_remote` の正規形 |
| `repository_checkouts` | User の Checkout。`(repository_id, user_id)` は一意（**User ごとに 1 つ**）、`path` は一意（**Directory は 1 つの Checkout に属す**）。`state` は `pending`（作成中の予約）か `ready`。`ready` のときだけ、その Directory の識別 `root_device` / `root_inode`（`st_dev`、`st_ino`。64 bit 符号なしを厳密に持てる `NUMERIC`）を持つ（DB の CHECK 制約。Scope を作るとき、置き換えられた Directory を見分けるため）。`user_id` は `users` を `RESTRICT` で参照する。`managed`（Migration `0364`）: PAW が作った Directory（Clone・新規）。`register_existing` の行だけ `false`。Repository を外すと `managed` の Directory だけを消す（Decision 0107 の 2）。既存の行は、`existing_path` の Repository の登録者の行と、登録者が消えた `existing_path` の Repository の全行を `false`、ほかを `true` にした |

- 子の Table は `(repository_id, project_id)` の組で `repositories` を参照するため、Project が食い違う行は作れません（DB の制約）。Repository の行の削除（削除した Project の `purge_projects`）で Remote と Checkout の行も消えます（`CASCADE`）。**File と GitHub の Repository は消えません。**
- Migration `0027` の `down_revision` は `0030` です（鎖は `0001 → 0025 → 0032 → 0040 → 0021 → 0033 → 0031 → 0050 → 0046 → 0052 → 0026 → 0087 → 0022 → 0083 → 0043 → 0030 → 0027`）。`0021`（`users`）と `0026`（`projects`）より後に置く必要があります（並べ直しでも保つこと）。`projects` と `users` への外部キーは、`0026` と同じ理由（`test_task_persistence.OfflineMigrationTest` が鎖全体の SQL の `FOREIGN KEY(project_id)` の有無を見る）で、`ALTER TABLE ... ADD CONSTRAINT` の手書きの文にしています。
- 入れ子の Repository の Table はありません。Checkout の Root が**今指している Directory**から都度求めます（下の「Tool Broker との継ぎ目」）。
- 許す値と長さは DB の CHECK 制約にも書かれています。`tests/test_repositories_schema.py` が、Model・Migration・実際の DB の一致と、各制約を破ったときの動作を検証します。

### Repository を追加する 3 つの経路（Manager。`project.repo.add`）

| 経路 | 内容 |
| --- | --- |
| `clone_from_github` | `owner/repo` または `https://<host>/<owner>/<repo>[.git]`（許可 Host だけ）を、実行 User の `<home>/workspaces/<project>/<repo>` へ `git clone` して登録する。`https` の綴り 2 つ（`.../r` と `.../r.git`）を Remote に登録する |
| `register_existing` | Ubuntu 上の既存 Repository を、そのまま登録する（Clone しない）。その Directory が実行 User の Checkout になる。名前は Directory 名（指定も可）。既定の Branch と `HEAD` を取得する |
| `create_local` / `create_github` | 新しい**空の** Repository を作る（`git init`。Template なし、File も Commit もなし）。`create_github` は `GitHubGateway` で GitHub にも作り、`origin` と Remote を登録する（既定の Gateway は `GitHubUnavailableError`）。**Gateway が返した Repository は、`origin` を書く前・Remote を保存する前に、Host・Owner・名前の 3 つすべてを `parse_github_source` と同じ規則（ドット区切り、`/`、制御文字、見た目の似た Unicode、長すぎる名前、`.git`、大文字の Host を拒否）で検証し、要求した名前と一致すること、導出する URL が Tool Broker の `normalise_remote` を通ることも確かめる。** 通らなければ `GitHubUnavailableError`（値は出さない。GitHub に Repository があるかもしれない旨を Log に 1 行） |

- **Project Repository へ管理ファイルを自動注入しません。** Backend が書くのは、`git clone` / `git init` が作るものだけです（`AGENTS.md`、`MEMORY.md`、`.personal-ai/` を作らず、Commit せず、Working Tree に File を足しません）。`tests/test_repositories_service_register.py` は、登録の前後で Repository の全 File と `git status`・`HEAD`・Commit 数が同じことを確かめます。
- **Checkout の分離。** Checkout は実行 User の Home の下に作られ（`<home>/workspaces/<slug>-<Project ID の先頭 8 桁>/<name>`）、他の User の Home には触れません。User ごとに 1 つ（`create_checkout`）で、他の Member は登録済みの Remote から自分で Clone します（Remote のない Repository は、作った User だけが Checkout を持つ。Decision 0017 の 8）。
- 登録は、Project 行の `FOR UPDATE`、名前・URL・Path の一意制約、上限（Repository 100 まで、Remote 8 まで）で、同時実行でも 1 つだけが通ります。長い Clone は Transaction を持たず、`pending` の行が名前と Path を予約します（この呼び出し自身の失敗・Cancel では、**自分の `pending` の行がまだあるときだけ**、その行、Directory、他の誰も Checkout を持たない新規の Repository を消します。行を先に消せなかった（`remove_checkout` / `remove_repository` が先に登録を解除した）ときは、**Directory を消さず**、呼び出しは `CheckoutGoneError` で終わります。登録解除は File に触れない約束で、解除の後に持ち主が Directory に足した作業を守るためです。Process が死んだ予約は Clone の Timeout の 2 倍で古いとみなし、次の作成が置き換えます。**残された Directory は自動では消しません**（次の作成は「既にある」で止まり、持ち主が消してから再実行します））。

### Path の安全性

既存 Repository の登録は、次を**この順に**確かめます（最初の失敗が答え。`PathProblem` の Enum で、Path そのものは Error に出ません）。

1. 絶対 Path で、正規の綴り（`..`、`~`、`\`、`%2e`、`//`、`/./`、末尾の `/`、制御文字を拒否）。解決済み（**どの成分も Symbolic Link でない**）。
2. 実行 User の Root（既定は Home。`{home}` / `{user}` を含む Root だけ許す）の**内側**（Root 自身は不可）。**他人の Home は Root の外**で、`/home/alice2` は `/home/alice` の内側ではありません。
3. Root より下に**隠し（`.` で始まる）成分がない**。Checkout Root（`workspaces`）自身とそれを含む Directory は不可。
4. Directory の持ち主が**実行 User の Linux Account**（uid）で、誰でも書ける（`o+w`）のではない。
5. `.git` は実際の Directory（File・Symbolic Link は不可。Linked Worktree と Submodule は登録しない）で、持ち主が同じ。`HEAD` / `config` が通常の File、`objects` / `refs` が実際の Directory、`objects/info/alternates` と `commondir` がない。
6. `git rev-parse` が、Work Tree と Git Directory は `path` と `path/.git`、Bare でない、と答える（`core.worktree` / `core.bare` の細工を拒否）。
7. 既定の Branch を決められる（`origin/HEAD`、なければ現在の Branch。Detached HEAD で決まらなければ拒否）。`origin` の URL は、`https`（User 情報なし）または許可 Host の GitHub の `ssh` 形式だけを登録し、**User 情報を含む URL は拒否**（値は Error にも出ません）。

Backend が作る Checkout は、`workspaces` と Project の Directory（0700）を **Home から 1 段ずつ `O_NOFOLLOW` で開いて**作り、最後の Directory は `mkdir` で作ります。確認と使用の間に Symbolic Link を差し込まれても拒否され、既にある Directory は再利用しません。

### git の実行

`git.py` の `SubprocessGitRunner` が、次を守ります（`tests/test_repositories_git.py` が、罠を仕掛けて「実行されないこと」と「同じ罠が素の git では動くこと」を確かめます）。

- **Shell を使わない**（`exec` 形式。呼び出し側の値は検証済みで、`--` の後か Option の値にだけ置く）。
- **環境は許可リスト**（`PATH` 固定、`HOME`、`LC_ALL`、`GIT_*` だけ）。Backend の環境変数（DB URL、Token、`GIT_DIR`、`SSH_*`）は渡らない。`GIT_CONFIG_GLOBAL=/dev/null`・`GIT_CONFIG_NOSYSTEM=1` で、User と System の設定も読まない。
- **Repository の設定に勝つ Option**（`-c core.hooksPath=/dev/null` / `core.fsmonitor=false` / `protocol.allow=never`（許可した Transport だけ `always`、既定は `https`）/ `submodule.recurse=false`）を毎回付ける。
- **Credential を Command 行にも Log にも出さない。** Log には Sub-command 名と理由だけ。Error は `GitFailure`（Timeout、出力超過、非 0 の終了、UTF-8 でない出力）の Enum だけで、git の出力を持たない。
- **Timeout と出力の上限**（既定 30 秒 / Clone 900 秒、64 KiB）。超えると **Process Group ごと** Kill する（Cancel でも Kill する）。
- **実行 User。** git は Backend の Process の Linux User として動く。それが Checkout の持ち主の Account でなければ、実行を拒否する（`identity_mismatch`）。**User を切り替える仕組みは実装していない**（配備で `GitRunner` を渡す。Decision 0017 の 4）。**人間の回答 2026-09-25: Userごとに割り振られたSSHで実行する方針。実装は別Issue [#105](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/105)。この PR は Backend の Process の User でだけ動く（従来どおり）。**

`ssh.py` の `SshGitRunner` は、同じ `GitRunner` Protocol のもう 1 つの実装です（Issue #105、[Decision 0029](../../docs/decisions/0029-per-user-git-runner-ssh.md)、2026-09-27 に Human が承認）。`SubprocessGitRunner` と `run_subprocess`（Timeout・出力上限・Process Group ごとの Kill）を共有し、次の点だけが違います。

- **接続。** `ssh <linux user>@127.0.0.1`（既定。`SshGitRunnerPolicy.host`）。User ごとの専用鍵（`SshKeyDirectory`。既定は `TemplateSshKeyDirectory`、ひな型 `{user}` を Linux User 名で埋める）。鍵 File は、接続の**前に毎回**「通常 File・group/other の権限ビットが 0・Backend の Process の実効 User の所有」を確認し、満たさなければ `ssh` を起動せず `GitFailure.SSH_KEY_UNAVAILABLE`。
- **ローカルの `ssh` 自身の環境も `PATH` だけ**（Backend 自身の環境・継承した `SSH_*` は渡らない）。`-F <ssh_config_path>`（既定 `/dev/null`）で Backend の Process の User 自身の `~/.ssh/config` を無視し、固定の Host Key（`known_hosts_path`）、`BatchMode=yes`・`StrictHostKeyChecking=yes`・`IdentitiesOnly=yes`・`RequestTTY=no`・`ForwardAgent=no` などを毎回付ける。
- **送る内容は 1 本の文字列。** `build_remote_command` が、Protocol Tag・cwd・`GIT_CEILING_DIRECTORIES`・`--`・`git_config_arguments` の列・git の副コマンドを、語ごとに `shlex.quote` してから空白で連結する（`ssh` 自身の連結に依存しない。Decision 0029 の 2）。**Forced Command の Wrapper（[`deploy/ssh-git-wrapper/paw_git_wrapper.py`](deploy/ssh-git-wrapper/paw_git_wrapper.py)、Issue #134。配備の手順と Human の確認のチェックリストは [`deploy/ssh-git-wrapper/README.md`](deploy/ssh-git-wrapper/README.md)）** が、この形式を解釈し、許可した副コマンド（`rev-parse`・`symbolic-ref`・`config`（読み取りだけ）・`clone`・`init`・`remote add`。Decision 0029 の 3 の表）だけを、Client の申告した `-c` を信用せず自分の Hardening で実行する契約になっている。
- **Wrapper（Issue #134）。** Decision 0036 の 13（PR #130）で足した `worktree`・`merge`・`merge-tree`・`merge-base`・`status` と `rev-parse` / `symbolic-ref` の追加の形も、Human の承認の条件つきで受け付ける: `-c` は固定の一覧の `key=value` そのものだけ（受け付けても git には渡さず、Wrapper 自身の Hardening と固定の作者を付ける）、`--git-dir=` / `--work-tree=` はその User の `workspaces` の中の正規化した Path だけ（Symbolic Link を解決した先で判定）。拒否は終了コード 126（git の 0/1/128/129 とも `ssh` の 255 とも重ならない）。中身のある Submodule の拒否だけは 125 で、`is_exactly_committed` はそれを `dirty`、126 を `git_failed` にする（Decision 0063）。Log は `syslog` に 1 行（理由コードと副コマンド名だけ。引数・Path・URL・`-c` の値は書かない）。
- **エラー。** `ssh` 自身が接続・認証を終えられない（Host unreachable、鍵拒否、Host Key 不一致、対象の Linux User が無い）ときは、`ssh` の慣例どおり終了コード 255 になり、`GitFailure.SSH_UNAVAILABLE`。0〜254 は Wrapper 経由の git 自身の終了コードで、これまでどおり `GitResult` として返る（`NONZERO_EXIT` の判定は呼び出し元）。SSH 接続失敗と Linux User 未作成は、この経路からは区別できない（Decision 0029 の 5）。
- **この PR は配線しない。** `SshGitRunner` は本番の呼び出し経路（`RepositoryService.from_policy` の `runner`）に差し込まれていません。実際に per-user Clone が動くのは、Wrapper Script・鍵・`sshd_config` が揃う配備後の別 Issue からです。`tests/test_repositories_ssh.py` は、実 SSH にも実 Linux User にも依存しない Fake の実行 File で確かめます。

### 認可と Audit

| 操作 | Capability | 備考 |
| --- | --- | --- |
| `clone_from_github`、`register_existing`、`create_local`、`create_github`、`add_remote`、`remove_remote` | `project.repo.add` | Manager だけ。Project は Active。Audit `REQUIRED`。Audit の `resource_id` は Repository の ID |
| `removal_preview`、`remove_repository` | `project.repo.remove` | Manager と、System Role の Owner / Admin（Member でなくても）。Agent には渡さない。Project は Active。Audit `REQUIRED`（`resource_id` は Repository の ID）。作業コピーを消すときは名前の入力と Passkey の Step-up（下の「Repository を外す」） |
| `set_acl` | `project.settings.manage` | Manager だけ。Active。Audit `REQUIRED` |
| `create_checkout` | `project.read`（Repository の ACL の `read`）と `workspace.use`（自分の Checkout） | Viewer も可。Active。`workspace.use` の Decision が `REQUIRED` の記録（`resource_kind=checkout`） |
| `remove_checkout` | `workspace.use` | 本人だけ。**File は消さない**。Project の状態を問わない |
| `get_repository`、`list_repositories` | `project.read` | ACL が `read` を許さない Repository は見えない |
| `list_my_checkouts` | なし（自分の行だけ） | Audit なし |
| `scope_entries`、`purge_projects` | なし（Backend 内部） | 下記 |

- PAW-027 は新しい Capability を足していません（`project.repo.remove` は Issue #364 の Decision 0107）。呼び出し側が渡す `Principal` の Project の Role は**無視**し、同じ Transaction で `project_members` から読みます。Owner / Admin も Member でなければ登録できません。
- **存在を明かしません。** Member でない User には、存在しない Project と同じ `ProjectUnavailableError`。ACL が `read` を許さない Repository は `RepositoryNotFoundError`。Audit を書けなければ許可は拒否になります（`Reason.AUDIT_UNAVAILABLE`）。Audit は Decision の記録で、結果の記録ではありません（失敗しても Event は残る）。
- `register_existing` は、認可の前に Path と git の検証をします（自分の Directory を自分の Linux User として読むだけで、Project の情報は出ません）。

### Repository を外す（Issue #364、Decision 0107）

`remove_repository(actor, project_id, repository_id, confirm_name=..., step_up=...)` は、Repository を 1 つ Project から外します。HTTP の Route（下見の `GET .../removal` と実行の `POST .../remove`）は下の「HTTP の API」、Web は後の PR です。

1. 1 つ目の Transaction（Project の行、Repository の行の順に `FOR UPDATE`）。終わっていない Task（`queued`・`running`・`waiting`・`paused`・`evaluating`）の**今の** Working Set にある、または書き込みの予約が生きていれば `RepositoryInUseError`（Task 最大 20 件と全体の件数。何も変えない）。作業コピーを消すとき（`managed` で `ready` の Checkout があるとき）は、`confirm_name` が名前と完全に一致すること（`RemovalConfirmationError`）と、`step_up`（Session の Passkey の Step-up を確かめる関数。なければ `RemovalStepUpRequiredError`）。そのうえで行に `removed_at` / `removed_by` を付け、Remote の行を消し（同じ URL をまた登録できる）、消さない Checkout（既存のディレクトリの登録と、Clone 中の予約）の行を消す。予約の Clone は `CheckoutGoneError` で終わり、Directory を残す。
2. Transaction の外で、`managed` の `ready` の Checkout ごとに、その持ち主として `CheckoutDirectories.remove_tree` で消す（記録した `(st_dev, st_ino)` と一致するときだけ）。`remove_tree` は Wrapper の `paw-dir/v1 rmtree` と一緒に次の PR で入る。今の 2 つの実装は持たないため、結果は `failed`（`unsupported`）で、何も消さず行を残す。
3. 2 つ目の Transaction で、消せた（`removed`・`absent`）Checkout の行を消す。消せなかった行は残り、同じ呼び出しの繰り返しが残りだけをやり直す。

外した Repository は、今の登録として読むすべて（一覧・個別・上限の数・Checkout の作成・Remote・ACL・`scope_entries`・`working_set_acl`・Preference の書き込み先・Backup）から外れ、過去の記録（Task の詳細と結果、PR）は外した行をそのまま読みます（`task_views.repositories` は `removed` を返す）。Task の側は、外した Repository で Task を作らず、Working Set に足さず、それを今の Working Set に持つ Task の `start`・`resume`・`unblock`・`retry`・`restart` を `RepositoryRemovedError`（409 `repository_removed`）で断ります（Repository の行を `FOR SHARE` で読む）。GitHub には何もしません。

### Tool Broker との継ぎ目

- `scope_entries(user_id, project_id, repository_id)` は、Tool Broker の `TaskScope.repositories` に入れる `ScopedRepository`（Path、解決した ACL、登録した Remote）を返します。最初が要求した Repository、続けて、同じ User の**入れ子の Checkout**（包含する・される `ready` のもの。それぞれの Project の ACL つき）です（Decision 0006 の 8(b)）。`tests/test_repositories_service_manage.py` が、Broker の `classify_targets` で「内側の Path が両方の Repository に触れる」ことと、URL が Remote で Repository に結び付くことを確かめます。
- **`scope_entries` は、Root が変わっていたら Scope を作りません（fail closed）。** Tool Broker は Root を `realpath` で解決するため、登録後に Checkout A が B への Symbolic Link に置き換えられる、B が A の Path へ改名される、といった操作の後で、保存した Path の文字列だけから入れ子を求めると、A の Scope に B が入らず、B の厳しい ACL が効きません。そこで、その User の `ready` な Checkout すべてを毎回検査します（保存した Path が実 Path で、Symbolic Link がなく、Directory で、Account の持ち主で、`ready` になったときに記録した `(st_dev, st_ino)` と一致）。要求した Checkout が登録どおりでなければ `CheckoutChangedError`。他の Checkout は、保存した Path または今解決される Path が同じ・上・下なら関連とし、関連するものが変わっていれば `CheckoutChangedError`、変わっていなければ入れ子として含めます。**変わった（消えた・移った・置き換わった）Checkout が Path の上では無関係でも、無条件には無視しません**: そのような Checkout（B）は、要求した Root（A）の下の新しい Directory へ**改名**されているかもしれず、そうなると Broker は A を通して B の File に触れ、A の ACL だけで分類してしまいます。そこで、`ready` になったときに記録した B の識別 `(st_dev, st_ino)` を、**A の Root の下の Directory から探します**（Directory だけを走査。Symbolic Link は辿らない。Directory Entry の Inode で絞り、一致したときだけ `lstat`。走査の上限は 20,000 Directory）。見つかれば `CheckoutChangedError`、上限に達して不在を証明できなくても（推測せず）`CheckoutChangedError`。**Checkout が 1 つも変わっていなければ、走査はしません。** 遠くで消えた Checkout が、A の走査で見つからなければ A の Scope を止めません。500 を超える Checkout は `TooManyCheckoutsError`（一部だけの Scope は作らない）。Error に Path は含まず、Log には Checkout / Repository の ID と理由だけを出します。
  - **閉じていないこと。** 確認は、読んだ瞬間の事実です。Scope を作ってから Broker が呼び出しを解決するまでの窓（check-then-use）は、Broker が呼び出しごとに Root と識別を確かめ直さない限り残ります（この Issue では行っていません）。`(st_dev, st_ino)` は Directory の中身の差し替えを見ません。Inode 番号は、削除の直後に再利用されうる（同じ Directory を消して作り直すと同じ識別になる可能性）ため、識別は Symbolic Link・改名による差し替えを検出する手段であって、完全な証明ではありません。Root の下の探索も、読んだ瞬間の事実です（探した後に B が A の下へ改名されると見えません）。別の Device へ複製（`cp`）された内容は、識別が違うので見つけられません（複製は登録された Directory ではない）。探索の上限（20,000 Directory）を超える大きな Root は、他の Checkout が変わっている間は Scope を作れません（安全側の誤検知）。
  - `tests/test_repositories_scope_roots.py` が、実際の Symbolic Link への置き換え（A → B）、B を A の Path へ改名、同じ Path の別の Directory、削除、File への置き換え、持ち主の変更、Path の途中の Symbolic Link、入れ子の移動、関連しない変化の無視、変わらない Tree、を確かめます。
- `purge_projects(project_ids)` は、`ProjectService.purge_expired` が返した ID のうち **Deleted になっている** Project の登録を消します。File と GitHub の Repository は消しません（要件）。

### 上限と入力の検証

全 Public Method が、DB と File System に触れる前に、全引数を型と範囲で検証し、`InvalidRepositoryInputError`（Field 名と `InputProblem` の Enum だけ。値は出さない）で拒否します（`bool` は `int` でない、ID は `uuid.UUID` か正規の文字列、Enum は Member、余計な値・制御文字・Surrogate・長すぎる値の拒否）。
`tests/test_repositories_service_validation.py` が、全 Method × 全引数 × 不正な値の表で確かめます。

### 制限と未確認の点

- **Per-user の Clone は、Backend の Process の User が Checkout の持ち主のときだけ動く。** 別の User の Home へは書けず、User を切り替える実行の仕組みは、この Issue にない（Decision 0017 の 4。PAW-028 も必要とする）。人間の回答 2026-09-25: Userごとに割り振られたSSHで実行する方針。SSH 経由の `GitRunner`（`SshGitRunner`）は Issue [#105](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/105) / [Decision 0029](../../docs/decisions/0029-per-user-git-runner-ssh.md)（2026-09-27 承認）で実装したが、**本番の呼び出し経路には配線していない**（Forced Command の Wrapper Script・鍵配布・`sshd_config` の変更は範囲外。実際に per-user Clone が動くのは、それらを備えた配備後の別 Issue から）。
- `create_github`（GitHub への新規作成）は PAW-028 の `GhCliGitHubGateway` で動く（`RepositoryService.from_policy` に `gh_runner` を渡したときだけ。渡さなければ既定どおり `GitHubUnavailableError`）。**Private Repository の Clone**（`clone_from_github`）も、`gh_runner` を渡したときだけ動く: `GitClient` が `clone` 自身の `-c credential.helper=!gh auth git-credential`（`gh auth setup-git` と同じ文字列）を付けて実行し、`gh` が呼び出し元 Linux User 自身の `gh auth login` から資格情報を解決する（この Backend は Token に触れない）。Global の git 設定は相変わらず読まない（`GIT_CONFIG_GLOBAL=/dev/null`）ため、`gh_runner` を渡さない構成では Private Repository の Clone はできない（下の「GitHub User Connection」の限界も参照）。作成後に登録が失敗しても、GitHub の Repository は削除しない（Log に 1 行）。
- Path の検証は確認した瞬間の事実で、持ち主は後で差し替えられる。`scope_entries` は Scope を作る瞬間に Root と識別を確かめるが、その後 Tool Broker が呼び出しを解決するまでの窓は残る（Broker が呼び出しごとに確かめ直すことに依存する）。
- Checkout の Path は、DB が保存できる **1024 文字かつ UTF-8 で 2048 Byte まで**です（`path` は一意な B-tree Index の Key で、Index の 1 Entry には約 2700 Byte の上限があり、1 文字は最大 4 Byte のため、文字数だけでは足りません。CHECK 制約 `ck_repository_checkouts_path_valid` にも同じ上限）。長い Home の Account が超える Path を作ると挿入の前に `PathRejectedError`（`too_long`）、`register_existing` の Path は `InvalidRepositoryInputError`（`too_long`）で拒否します（`tests/test_repositories_path_length.py`。境界は、ASCII の 1024 文字が可・1025 文字が不可、4 Byte 文字を含む 2048 Byte が可・2049 Byte が不可）。Remote の URL も同じ理由で Byte 数（1024）で上限を持ちます。
- 既存の Directory を、登録済みの Repository の自分の Checkout として取り込む操作は、この Issue にない（Remote の照合が要る）。名前の変更もない。
- 別の Linux User の権限での実 Clone は、この環境では試せていない（別の User の Account を作れない）。「別の User の Directory」の拒否は、その Path だけ別の持ち主を返す方法と、別の uid の Account で確かめている。
- 「アクセスできる GitHub の Repository の一覧から選ぶ」（要件）は UI（PAW-061）に依存し、この Issue にない。`clone_from_github` は、指定された Repository を Clone するだけ。
- Web の UI（PAW-061）と HTTP の Endpoint はない。

### 実装の由来

以前の Issue の独立 Review が見つけた指摘（入力の検証、Error に値を出さない、Resource の後始末、Test は変異させて確かめる、など）を、実装の前に適用した。この Issue の独立 Review（Claude / Codex）は、まだ受けていない。

### Test

`PAW_TEST_DATABASE_URL` を設定すると、実 PostgreSQL と実 git（一時 Directory の Repository。`https://github.com/` は Local の Bare Repository に向ける）で動きます。設定がなくても、検証・Path・git・GitHub の解析・設定の Test は動きます。
`tests/test_repositories_grants.py` は、Service の Test Class を **Superuser でない Application の Role** で実行し、Migration が与える権限が過不足ないことを確かめます。
`tests/test_repositories_ssh.py`（`SshGitRunner`。DB を使わない）は、実 SSH にも実 Linux User にも依存しません。`ssh_executable` を、この Test だけが書く Fake の実行 File に差し替え、Fixed Option（鍵・Port・`BatchMode` 等）の送出、Wire Format の往復（敵対的な文字列を含む）、`ssh` 自身の終了コード 255 の特別扱い、鍵が使えないときに `ssh` を 1 度も起動しないこと、を確かめます。

`tests/test_ssh_git_wrapper.py`（Wrapper。DB を使わない）は、現在の User と一時 Directory だけで、Backend が送るすべての形が受け付けられること、拒否されるべき呼び出し（他の Path への `--git-dir`・Symlink による脱出・一覧にない `-c`・`push` / `checkout` 等）が拒否されること、Log と stderr に Secret・Path が出ないことを確かめ、実際の Wrapper を `SshGitRunner` の後ろに置いて（`sshd` の代わりの Fake が `$SSH_ORIGINAL_COMMAND` を設定して起動する）`GitClient` と Decision 0036 の worktree の操作を本物の git で動かします。

## GitHub User Connection（`gh auth`）

[PAW-028](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/25)で実装しました。要件は「Git / GitHub」の `[FIXED] GitHub認証方式`（V1 は GitHub App を使わず、Linux User ごとに `gh auth login` する）と、
Implementation Backlog の受け入れ条件（Linux User ごとの認証状態を認識する、token / private key を Admin UI へ出さない、issue / PR / API 操作を対象 User の Identity で実行する）です。
**Migration も新しい Table もありません**（下の「新しい Decision を起票しなかった理由」）。`repositories/github_connection.py` の 1 File で、既存の `repositories` package を拡張しています。

- **接続状態の認識。** `GitHubConnectionService.status(actor, user_id, *, hostname=None)` が `gh auth status --hostname <host> --json hosts` を、その User の Linux Account **として**（`GhRunner`）実行し、`CONNECTED`（`login` 付き）/ `NOT_CONNECTED` の 2 値のどちらかを返します。`--show-token` は一切渡さないため、`gh` 自身が返す JSON に token は元から入りません。パースできない出力・`gh` 自身が Fatal と報告した終了コード（`--json` は認証状態だけでは 0 のまま終わるため、非 0 は「確認できなかった」の意味）は `GhCommandError` で拒否し、`NOT_CONNECTED` に丸めません（推測しない。fail closed）。
- **Admin UI に token / private key を出さない。** `GitHubConnectionStatus`（`hostname`・`state`・`login` の 3 Field だけ）には、そもそも token や鍵を入れる Field がありません（`__post_init__` が `login` の形も検査し、`gh` の出力を無条件に信用しません）。
- **issue / PR / API 操作を対象 User の Identity で実行する経路。** `GhRunner`（`SubprocessGhRunner`）が、その経路そのものです。`git.py` の `GitRunner` と同じ規律（許可リストの環境、Shell なし、Timeout、出力の上限、**実行 User が Account の持ち主でなければ拒否**）で `gh` を動かします。`GhCliGitHubGateway` が、`repositories/github.py` の継ぎ目 `GitHubGateway` をこれで実装し（`create_repository` は `gh repo create` を実行 User 自身の Identity で呼ぶ）、`RepositoryService.from_policy(..., gh_runner=...)` で配線します（`gh_runner` を渡さなければ、従来どおり `UnavailableGitHubGateway`）。issue / PR の作成はまだ呼び出す側がなく（`pr.create` / `project.pr.create` は Capability だけが宣言済み）、`GhRunner` は後続の Issue が同じ経路を再利用するための土台です。
- **認可。** 自分の状態を見るのは `github.use`（`Scope.SELF`、Decision 0004）。**他の User の状態を見るのは、新しい Capability を足さず、既存の `admin.usage.view` を使います**（`docs/SECURITY_RBAC_AUDIT.md` の Usage Dashboard が User 別に「Repos/PRs」を含む一覧であるため、その一部として扱いました。`ConnectionService`（PAW-030）が自分 / 他人の閲覧をまさに `agent.use` / `admin.usage.view` で分けているのと同じ形です）。`Authorizer` が判定のたびに Audit を書きます（`REQUIRED`）。
- **実行 User の制約は Decision 0017 の 4 のまま。** `gh` も git と同じく、Backend の Process の Linux User としてしか動きません。別の User として動かす仕組み（User ごとの SSH）は別 Issue [#105](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/105) で、この PR には含みません。Decision 0017 の 4 は「PAW-028 も同じ仕組みを必要とする」と既に書いており、この制約自体は新しい判断ではありません。
- **Private Repository の Clone（`repositories/service.py::clone_from_github`）にも同じ経路を使う。** `RepositoryService.from_policy(..., gh_runner=...)` は `GitClient` を `credential_helper=True` で組み立て、`clone` だけに `-c credential.helper=!gh auth git-credential` を足します（`git clone` 自身の `-c` で、`.git/config` にだけでなく Clone そのものにも効く。git の File 由来の設定を全て切る `GIT_CONFIG_GLOBAL=/dev/null` の影響を受けない）。`gh` は Command Line から渡された固定の文字列であり、この Backend が Token を読み書きすることはありません。`gh_runner` を渡さない構成（既定）では、この `-c` は付かず、以前と同じく Private Repository の Clone は失敗します。
- **`gh` が `SAFE_PATH` の外にある構成。** `SubprocessGhRunner(gh_executable=...)` を使うときは、`from_policy(..., gh_executable=...)` にも同じ実行File Pathを渡してください（既定は `"gh"`）。渡さないと、状態確認・Repository作成は設定した実行Fileで動くのに、Private Repository の Clone だけ、gitの固定 `PATH`（`SAFE_PATH`）上のbareな `gh` を探しに行き、見つからず失敗します（Codex Reviewの指摘、P2）。

### 新しい Decision を起票しなかった理由

Implementation Backlog の受け入れ条件 3 つは、上のとおり実装できました。曖昧な判断が必要な点は次のように解消し、新しい Decision（`0030` 相当）は起票していません。

1. **認証手段（対話的な `gh auth login` か token 配置か）**: 要件が `[FIXED]` で「Linux User 自身の `gh auth login`」と決めており、選択の余地がありません。Backend は `gh auth login` 自体を一切起動しません（対話的な Web 認証は User 自身の端末で行う。REQUIREMENTS の「GUI から接続フローを開始できるようにする」は HTTP の Endpoint も UI もまだない現状のこの Package の範囲外で、PAW-027 の README も同じ理由で「HTTP の Endpoint はない」と明記しています）。
2. **複数 User が同じ Linux User を共有するケース**: Decision 0017 の 3 が `login_name` を Linux User 名とし、Workspace の User と Linux Account を 1 対 1 に決めています。この PR はその対応をそのまま再利用するだけで、新しい選択をしていません。
3. **失効・再認証の UI / API の範囲**: `gh auth logout` や再認証を始める API はこの PR にありません（HTTP の Endpoint がまだ存在しないため、Admin UI からの失効操作という具体的な形も定まりません）。状態は `gh auth status` を都度実行して求めるだけの読み取りで、Backend は何も保存しないため、「失効」という操作の対象になる保存済みの状態自体がありません。
4. **他の User の接続状態を見る Capability**: 新しい Capability を足さず、既存の `admin.usage.view`（Decision 0004、Scope.SYSTEM、委任不可、Audit `REQUIRED`）を再利用しました。Decision 0024 が示すとおり、この Repository は新しい Capability を足すこと自体を Decision の対象にしていますが、今回は**足していない**ため、その対象になりません。

### GitHub User Connection の制限と未確認の点

- Decision 0017 の 4 と同じ理由で、**この環境では 1 つの Backend Process の User の分しか確認・実行できません**（他の Linux User の `gh auth status` は `IDENTITY_MISMATCH` で拒否されます）。Issue [#105](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/105) の SSH 経由の Runner ができるまで、複数 User の接続状態を Admin が一度に見る運用はできません。
- 実際の GitHub アカウントでの `gh auth login` / `gh repo create` は試していません（`SubprocessGhRunner` に差し込む `gh` は Test 用の Script で、実 `gh` 自体の動作は本物の `gh` の契約を信用しています）。
- `gh auth status` の JSON がホストごとに複数の Active でない Account を持つ場合、`active: true` の 1 件だけを見ます（`gh` 自身が Host ごとに Active な Account を高々 1 つに保つ前提）。
- `gh repo create` の出力を、GitHub の URL として `parse_github_source` でもう一度検証していますが、これは `create_local` / `create_github` の既存の契約（`check_created_repository`）をそのまま踏襲したもので、この PR 独自の検証ではありません。
- Admin が他の User の接続状態を一覧で見る画面・API はありません（`GitHubConnectionService.status` は 1 User ずつです）。

## Task / DAG / 操作 / PR の記録の HTTP API（Issue #185）

PAW-062 の画面（`/agents`、`/pulls`、Web の `src/tasks/apiSource.ts`）の接続先です。`paw_backend/api/v1/tasks.py` が経路、`paw_backend/api/v1/task_views.py` が一覧と見える範囲の読み取りで、状態・遷移・予算・DAG は既存の `TaskService`・`DagStore`・`BudgetTracker` が返すものをそのまま出します。方針は [Decision 0067](../../docs/decisions/0067-task-pr-http-api.md)（**Approved**）です。

| Endpoint | Capability | 内容 |
| --- | --- | --- |
| `GET /api/v1/tasks` | `tasks.list`（User・Admin・Owner。委任不可、読み取り専用） | 読める Project の Task（更新の新しい順、`limit` 1〜200、既定 100）。状態・待機理由・Priority（最後の Queue Entry）・Card の Repository・最後の Start の時刻 |
| `GET /api/v1/tasks/{task_id}` | Task の Project の `project.read` | `restore` の Task、Working Set と今の Attempt での Branch / Worktree / Review / Evaluation / PR（Project から外した Repository は `removed: true`。Decision 0107 の 4）、今の Attempt の DAG と Node の試行（Placement・Agent・Model・Error の種類）、今の Step とそのツール呼び出し、予算（Preset と 6 項目）、結果があるか（`result`: `none` / `available` / `hidden`。結果そのものは載せない） |
| `GET /api/v1/tasks/{task_id}/result` | Task の Project の `project.read` と、Working Set に一度でも入ったすべての Repository の `project.read` | 読み取りだけの `completed` の Task の結果（`{"nodes": [{"key", "role", "title", "summary"}], "completed_at"}`、Plan の順）。下の「読み取りだけの Task の結果」 |
| `POST /api/v1/tasks/{task_id}/controls` | Task の Project の `project.task.run`（Audit 必須） | `{"command", "expected_version", "reason"?, "agent"?, "model"?}`。遷移表が判定（409 `illegal_transition`）、Version が違えば 409 `task_conflict`、今の Working Set に Project から外した Repository があれば Resume / Retry / Restart は 409 `repository_removed`、Stop Now の理由なしは 422。Resume / Retry / Restart は作成者だけ（403 `task_creator_only`）で、同じ Transaction で Queue へ戻す。応答は操作後の Task |
| `GET /api/v1/pull-requests` | `tasks.list` | 読める Project の Task が記録した PR と、Backend の判定の `merge_ready`（Project から外した Repository の PR は `repository_removed: true`）。Merge の経路はない |
| `GET /api/v1/pull-requests/{record_id}` | `tasks.list` | PR の記録 1 件（一覧の上限の外の記録を PR 画面で開く）。他 Project・読めない Repository・ない記録は同じ `404 pull_request_not_found` |

- 一覧の Project は Session の Membership から、Project ごとに Policy で `project.read` を判定します。Repository は、その ACL で `project.read` があるものだけを出し、ない Repository は名前も PR も出しません。
- 存在しない Task と、読めない Project の Task はどちらも 403 です（Guard が区別しない）。
- Task の入力、Log、Node の Goal / 結果、Event の詳細は返しません。例外は読み取りだけの Task の結果だけです（[Decision 0098](../../docs/decisions/0098-read-only-task-result-api-and-screen.md) が Decision 0067 の 2 のその部分を Supersede）。
- 一覧の `capacity` は Compute Scheduler の並列の上限と VRAM です（[Decision 0084](../../docs/decisions/0084-task-list-parallel-limit-and-vram.md)。推奨どおりに実装）。`parallel_limit` は Main Model の GPU で動いている Coding の Lease（`running`）と、Main の最も長い Context（KV Pool の Coding の取り分まで）の Agent をあと何件受け付けるか（動いている Agent も最も長い Context まで伸びるとして数えた残りで。`ComputeScheduler.coding_capacity()`。読むだけで何も予約しない）の和で、Context が埋まるほど下がり、Main が GPU にいない・Probe が古い・Exclusive・縮退の 4 段目以降は `running` だけです。`vram_used_bytes` / `vram_total_bytes` は Probe の最新の読み取り（新しいときだけ）で、System Health の詳細を見られる人（`admin.system_health.view`、Owner / Admin。Decision 0059 の 3）にだけ返し、他は `null` です（判定は Policy だけで Audit しない）。Scheduler のない構成（`create_app(compute=None)`）と Main Model のない構成では `capacity` が `null` で、画面は表示しません。

Test: `tests/test_tasks_api.py`（PostgreSQL。見える範囲、ACL、操作の権限、Version、遷移表、Queue、Merge Ready、並列の上限と VRAM の見える範囲）、`tests/test_compute_scheduler.py` の `CodingCapacityTest`（並列の上限の計算）。

### 読み取りだけの Task の結果（Issue #290、Decision 0098）

方針は [Decision 0098](../../docs/decisions/0098-read-only-task-result-api-and-screen.md)（**Approved**）です。Migration はありません（`task_events` の `(task_id, seq)` の Index で `complete` の Event を読む）。

- 結果があるのは、読み取りだけの Task が `completed` のときだけです（`complete` の Event の `detail.result`）。普通の Task、`completed` でない読み取りだけの Task は 404 `task_result_not_found`、詳細の `result` は `none`。
- 読めるのは、Task の Project に `project.read` があり、かつ Task の Working Set に**一度でも入ったすべての Repository**（`task_repositories` のその Task の全部の行。`change_working_set` で外した行、入れ直した行、Retry の前の Attempt の行を含む）を今の ACL で `project.read` で読める人です。要約は Repository ごとに分けられないので、1 つでも読めなければ全部を出しません。作成者も同じ条件で、所属しない Owner / Admin は Task そのものが 403 `forbidden`（今までどおり）。登録が消えた Repository は ACL がないので誰も読めません（`repo_acl_unresolved`）。
- 読めないときは 403 `task_result_forbidden` で、その拒否は他の `project.read` の拒否と同じく Capability の監査（`audit_events`、`resource_kind` は `repository`）に残ります。成功した読み取りは監査しません（`DENIED_ONLY`）。詳細の `result` は `hidden` で、読めない Repository の名前・数はどこにも出しません（読めない Repository が少なくとも 1 つあることだけを開示する。Decision 0098 の 7）。
- 文字列は**保存したまま返し、`redact_text` に通しません**（Decision 0098 の 2 の C。Human の選択）。Tab と改行以外の制御文字（C0・DEL・C1）だけを `\uXXXX` の見える Escape にします（`integration.changes.visible_text`、PR の差分と同じ関数）。保存した Event の行は変えません。大きさは保存の上限（1 MiB）の中で全部を返し、Page 送りも切り詰めもしません。
- 詳細（`GET /tasks/{task_id}`）は数秒ごとに読まれる軽い答えなので、`result` の状態だけを載せ、本文は載せません。
- Plan の受け入れ（`orchestrator/plan.py`）で、`redact_text` に通すと変わる Node の `key` / `title`（高い確度の Token の形に加え、`DB_PASSWORD=...` の代入の形と `--password ...` の Flag の形）を拒みます（`InvalidPlanError` の `credential_in_plan`。Planner の失敗として次の Planner へ。読み取りだけでない Task も同じ）。基準は `tools.credentials.would_redact`（`redact_text` の置き換えの数が 1 以上）で、Tool の引数を拒む `contains_credential_plaintext`（高い確度の形だけ）は変えません。Planner の Prompt にも「Key と Title に代入・Flag・秘密を書かない」（`agents/local.py` の `PLAN_TEXT_RULE`）を足しました。`token: refresh 処理` のような Credential でない題も拒まれうる誤検知は、Decision 0098 の 8 で受け入れています。DAG と Board の `title` は今までどおり Redact せずに返します（受け入れの時だけの規則）。

Test: `tests/test_tasks_result_api.py`（PostgreSQL。結果の形と順・Viewer・`none` / `available` / `hidden`・ACL で拒否された Member（作成者を含む）・外してから完了した Repository・入れ直した Repository・Retry の前の Attempt の Repository・登録の消えた Repository・拒否の監査・Redact しない・制御文字の Escape・最大の結果）、`tests/test_orchestrator_plan.py` と `tests/test_orchestrator_read_only.py`（`credential_in_plan` と次の Planner、Prompt）、`tests/test_tools_credentials.py` の `WouldRedactTest`、`tests/test_authz_routes.py`（Guard）。

### Task の作成（Issue #274）

Task を作って Queue に入れる正規の入口です（Web の `エージェント / タスク` › `新しいタスク`）。運用者の Script から `TaskService.create_task` を呼ぶと、権限の判定と作成の監査が飛ばされるので、本番の Task はこの入口から入れます。

| Endpoint | Capability | 内容 |
| --- | --- | --- |
| `POST /api/v1/projects/{project_id}/tasks` | Project の `project.task.run`（Audit 必須）と、Working Set の各 Repository の ACL | `{"title", "instruction", "repositories": [{"repository_id", "role"}], "budget_preset"?, "request_key"?, "read_only"?}`。201 で `GET /tasks/{id}` と同じ形の Task（`queued`、Priority `normal`、`read_only`） |

- Working Set は 1〜32 件、同じ Repository は 1 回（422 `duplicate_repository`）、`target` が 1 つ以上（422 `no_target_repository`）。各 Repository はその ACL で、`referenced` は `project.read`、`working` / `target` は `project.repo.write` を判定します（[Decision 0035](../../docs/decisions/0035-working-set-capability-grants-and-legacy-tasks.md) の 3。`project.repo.write` は Audit 必須）。Project の外・ない・読めない Repository は同じ 404 `repository_not_found`、読めるが書けない Repository を `working` / `target` にすると 403 `repository_write_forbidden`。どの役割の Repository も、Task の Agent が使うので、その ACL で `project.task.run`（Repository では `agent` の権限）も判定し、`agent` を許さない Repository は 403 `repository_agent_forbidden`（`decide_agent` が実行時に拒むため、作成の時点で断る）。
- Project が Archived / Pending deletion / Deleted / 所属しない Project は Guard が 403（Audit の理由 `project_state_forbids` など）。Guard の後で Active でなくなった Project は、`create_task` の Gate が 409 `project_not_active` で拒み、何も書きません。
- 指示文（1〜20,000 文字）は Task の入力 `{"instruction": ...}` として保存し、Planner に渡ります。タイトルは 1〜200 文字。タイトルも指示文も、空白・改行だけ（Web の `trim()` と同じく U+FEFF も空白）なら 422 `invalid_command_argument`（#278）。
- `create_task(..., in_transaction=...)` の同じ Transaction で、Queue の Entry（`normal`）と Budget の Preset（`standard` / `long`、既定 `standard`。`unlimited` は誰が選べるかが決まるまで 422）を、`Orchestrator.enqueue_task` と同じ順に書きます。Queue に入らない Task・Budget のない Task は残りません。
- 作成の監査は、他の作成の Route と同じく Capability の判定の行（`audit_events`）と、Task の `create` の Event（作成者と Working Set）です。
- CSRF は他の POST と同じ（`SameSite=Strict` と Origin の検査）。
- 再送: 任意の `request_key`（1〜64 文字の英数字と `. _ : -`。Web はフォームごとに UUID）を送ると、同じ人が同じ Project で同じ Key を 24 時間以内に送り直したとき、作らずに最初の Task を返します（応答が失われたときの再送で Task が 2 つにならない）。Key は `create` の Event の `detail.request_key` に残し、その Project の自分の最近の Task から（Project の Index と `(task_id, seq)` で）探し、Project・人・Key の Advisory Lock で同時の Request を順に並べます。Key がなければ毎回作ります。
- Priority は受けず、常に `normal` です。この入口では `target` が必須です（Service の `create_task` は Decision 0035 の 3 のとおり `target` なしも受けます）。再送・Priority と Unlimited・`target` は [Decision 0094](../../docs/decisions/0094-task-create-entry-open-points.md)（Approved）の 2〜4 です。
- 読み取りだけの Task（[Issue #279](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/279)、Decision 0094 の 1 の A）: `"read_only": true` で作ると、Task の行の `tasks.read_only`（Migration `0279`）に残り、`create` の Event の `detail.read_only` にも出ます。
  - Working Set は `referenced` だけ（1 つ以上。`target` は要らない。`working` / `target` は 422 `read_only_repository_role`）。各 Repository の判定は上と同じ（`project.read` と `agent`）。後から `working` / `target` にする変更は `change_working_set` が拒みます（`read_only_task`）。
  - Plan の受け入れで `worker` の Node を含む Plan を拒みます（`InvalidPlanError` の `worker_in_read_only_task`。Planner の失敗として次の Planner へ）。`submit_plan` も同じです。Planner には、Worker を使えないことを伝える Prompt を渡します。
  - 書き込みの Capability と Tool は出しません: Orchestrator が親の Grant を書かない役割の上限（`READ_ONLY_TASK_CAPABILITIES`）に絞り、`StoredTaskAuthority` も同じ Grant を返します。`referenced` の Repository は Tool Broker でも書き込みを拒みます。
  - DAG が成功すると、統合・Evaluation・PR なしに `running` から `completed` にします（`READ_ONLY_TRANSITIONS`。Begin evaluation はありません）。成功した各 Node の `key`・`role`・`title`・`summary` を `complete` の Event の `detail.result` に残します（全体の結果は DAG の Node に残る）。変更が記録された Repository があれば、Decision 0030 の 5 の完了の条件はそのまま効きます。

Test: `tests/test_tasks_api.py` の「creating a task」（権限なし・`target` なし・停止中の Project・Gate の 409・ACL・Body・Origin・監査と `create` の Event・Queue と Budget・`request_key` の再送と同時送信、`agent` を許さない Repository、読み取りだけの Task）、`tests/test_task_in_transaction.py`（`create_task` の `in_transaction`）、`tests/test_task_read_only.py`（遷移と Working Set）、`tests/test_orchestrator_read_only.py`（Worker の拒否・`referenced` だけで始まる・DAG の成功で `completed`・書き込みの Capability と Tool を出さない）、`tests/test_task_read_only_migration.py`。

### PR 画面とモバイルの Board（Issue #185 の 6、Decision 0078）

PR 画面の「変更されたファイル」「レビューの要点」「監査」と、MobileDiff（差分）・MobileApproval（Tool の承認）の Board の接続先です。`paw_backend/api/v1/boards.py` が経路、`paw_backend/api/v1/board_views.py` が読み取りです。方針は [Decision 0078](../../docs/decisions/0078-pr-screen-and-mobile-board-api.md)（推奨どおりに実装）です。

| Endpoint | Capability | 内容 |
| --- | --- | --- |
| `GET /api/v1/pull-requests/{record_id}/files` | `tasks.list` | PR を届けたときに記録した変更ファイル（Path・前の Path・状態・追加 / 削除の行数・Patch の有無）と合計。記録がなければ `recorded: false` |
| `GET /api/v1/pull-requests/{record_id}/files/{index}` | `tasks.list` | 1 ファイルと、その Patch（Unified Diff。上限つき・Credential は Redact 済み）。ないファイルは 404 `file_not_found` |
| `GET /api/v1/pull-requests/{record_id}/review` | `tasks.list` | 記録された Review / Evaluation と、その Attempt の DAG の Reviewer Node（Agent・Model・状態・終了時刻）。Check の本文は返さない |
| `GET /api/v1/pull-requests/{record_id}/audit` | `tasks.list` | その Task と、その Task の Tool の承認の `audit_events` の行（新しい順、`limit` 1〜100、既定 50）。時刻・Action・allow / deny・理由・`agent` / `person` / `system` だけ |
| `GET /api/v1/approvals` | `tasks.list` | 本人が決める（`requester_user_id` が本人の）、読める Project の `pending` で期限内の Tool の承認（`task_id` で絞れる、`limit` 1〜100）。`summary`・Level・Task の題名と Agent・読める Repository の名前・期限 |
| `GET /api/v1/approvals/{approval_id}` | `tasks.list` | 上の 1 件（一覧の上限の外の承認を Sheet で開く）。本人のものでない・決定済み・期限切れ・ないものは同じ 404 `approval_not_found` |
| `POST /api/v1/approvals/{approval_id}/decision` | 承認の Project の `project.task.run`（Audit 必須） | `{"decision": "approve" \| "reject" \| "approve_for_task"}` を `ApprovalService` で。本人以外は 404 `approval_not_found`、決定済みは 409 `approval_not_pending`、期限切れは 409 `approval_expired`。`strong_approval` の承認は 403 `strong_approval_unavailable`（Step-up は Fail closed のまま。拒否はできる） |
| 〃 `approve_for_task` | 同上 | 「このタスクの間は許可」（[Decision 0085](../../docs/decisions/0085-task-scoped-tool-approval-grant.md)、**Approved**）。承認し、同じ Transaction で Grant を作る（`{"outcome": "approved_for_task", "grant_id": ...}`）。一覧の `task_grant_allowed` が偽の承認は 409 `task_grant_not_allowed`（承認は pending のまま）、Task が動いていない・Run が替わったは 409 `task_not_active`、上限は 409 `task_grant_limit_reached` |
| `GET /api/v1/tasks/{task_id}/approval-grants` | `tasks.list` | 本人の、Task の現在の Run の有効な Grant（「このタスクで許可中」）。Tool・元の承認の `summary`・作った時刻・使った回数。読めない Project の Task は空 |
| `POST /api/v1/approval-grants/{grant_id}/revoke` | `tasks.list`（Service が本人と Admin / Owner だけに許す） | Grant を取り消す（後の呼び出しは毎回の承認に戻る）。他の人とない Grant は 404 `grant_not_found`、取り消し済みは 409 `grant_not_active` |

- PR の 4 つの経路は、`GET /api/v1/pull-requests/{record_id}` と同じく、PR を読める人だけに答えます（Project と Repository の `project.read`。それ以外とない記録は 404 `pull_request_not_found`）。
- 変更ファイルと差分は、Integration Gate が PR を記録し、Task を完了させた後で `integration/changes.py` の `ChangeRecorder` が（Gate が Task を完了させた後で）GitHub の `pulls/{n}/files` を作成者の `gh api` で読み、`pull_request_changes`（Migration `0190`）に保存したものです。ファイルは最大 300、Patch は先頭 50 ファイル・各 9,000 文字まで（Redact の後で行の切れ目で切る）、`gh` の出力の上限に最悪の名前でも収まる Page の大きさで読みます。全体で 120 秒、読む前と後に PR の Head が確認した Commit であることを確かめ、失敗しても Task は止めません（Best effort。完了の経路の外）。`IntegrationGate(changes=...)` に渡します（Gate の本番の組み立ては Gate を動かす Issue で行うため、それまで本番では「記録されていません」）。
- Migration `0190` は `pull_request_changes`（Application の Role は SELECT・INSERT・記録の列の UPDATE）と、Index `ix_audit_events_resource (resource_id, occurred_at)`・`ix_tool_approvals_pending_requester`（`pending` の行だけ）を足します。
- Merge の経路はありません。

Test: `tests/test_pull_request_boards_api.py`（PostgreSQL。見える範囲、差分、Reviewer、Audit の行の範囲と形、承認の一覧と承認・拒否・Strong Approval・本人以外）、`tests/test_task_grants_api.py`（PostgreSQL。「このタスクの間は許可」の経路）、`tests/test_pull_request_changes.py`（GitHub の Fake と実際の `jq`: 上限・Redact・出力の上限・途中で変わった PR、Recorder の Best effort、Migration 0190 と Model の一致）、`tests/test_worktrees_gate.py`（PR の記録の後にだけ読み、失敗しても Task は完了する）。

## 依存 Package

依存は `pyproject.toml` で完全一致に固定しています。
CI は pre-commit の専用環境で Test を実行するため、同じ Version を
[.pre-commit-config.yaml](../../.pre-commit-config.yaml) の `additional_dependencies` と
[requirements-ci.txt](../../.github/requirements-ci.txt) にも書きます。
3 か所の一致と、Backend が import する Package の宣言漏れは
[test_dependency_pins.py](../../.github/scripts/test_dependency_pins.py) が検査します。
依存を追加・更新する場合は 3 か所を同時に変更してください。
PAW-023 は `webauthn`（py_webauthn。WebAuthn の検証。`auth/passkeys/ceremony.py` だけが import する）と `cryptography`（Test の Software Authenticator が実際に署名するために直接 import する）を追加しました。どちらも最新の Version を固定しています（選定の理由は Decision 0025）。
Issue #208（Decision 0083）は、Test だけで使っていた `httpx` を実行時の依存に移しました（`agents/chat.py` が Local の Model の Server を呼ぶため。Release は dev の依存を入れないので、Application が import する Package は実行時の依存でなければなりません。`test_dependency_pins.py` が検査します）。

## 今後の Issue

[PAW-021](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/18)（Owner Setup）、
RBAC（PAW-025）、Task Lifecycle（PAW-032）、Task Queue / Budget / Loop 検知（PAW-033）、Tool Broker（PAW-031）、Memory Schema（PAW-040）、Research Scratch Store（PAW-050）、Research Provider Adapter（PAW-051）、Research Privacy Filter（PAW-053）、Evidence / Claim Provenance（PAW-052）は、この Skeleton の上に実装済みです。
PAW-022（Login / Session / Password）は Owner Setup の Token を受け取る側として実装済みです（[Login / Session / Password Policy](#login--session--password-policy)）。PAW-023（Passkey / Step-up）も実装済みです（[Passkey / Step-up](#passkey--step-up)。Decision 0025 は Approved）。PAW-024（User Invite / Device Pairing）も実装済みです（[User Invite / Device Pairing / Lifecycle](#user-invite--device-pairing--lifecycle)。Decision 0033 は Approved）。
Memory の Journal と背景の整理（PAW-041）は、Memory Schema の上に実装済みです。検索は [Hybrid Retrieval（PAW-043）](#hybrid-retrieval) が Memory Schema の上に実装済みです。Conflict / Versioning と確認 Flow は PAW-042 以降で、その上に実装します。
Research Privacy Filter（PAW-053）と Evidence / Claim Provenance（PAW-052）は、Research Provider Adapter の上に実装済みです。Research の Provider（Direct Web、Docs、GitHub、OpenCode）の Adapter は、Research Provider Adapter の上に実装します。外部送信の Audit を Audit Log へ保存する実装は、後続の Issue です。
受け入れ基準は [Implementation Backlog](../../docs/IMPLEMENTATION_BACKLOG.md)、
実装時に選択できる事項は [Requirements Freeze Review](../../docs/REQUIREMENTS_FREEZE_REVIEW.md) を参照してください。
