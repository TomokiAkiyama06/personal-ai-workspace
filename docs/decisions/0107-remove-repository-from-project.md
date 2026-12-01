# Project から Repository の登録を 1 つだけ外す（登録の行の扱い、作業コピーの削除と Wrapper の新しい操作、使っている Task、過去の記録の表示、権限と Audit、取り消し、GitHub、API・Web・PR の分け方）

- Status: Approved
- Approval: 2026-12-01、Human が作業 Session（Claude Code）内で、判断点 1〜6 を質問の Dialog で推奨どおりに答え（Draft の前）、PR [#365](https://github.com/TomokiAkiyama06/personal-ai-workspace/pull/365) の「Human に確かめてほしいこと」1〜4 を質問の Dialog で答えて承認（1 は「Dialog に持ち主ごとに出すだけ」、2〜4 は推奨どおり: 末尾の「承認時の決定」）
- Date: 2026-12-01（承認 2026-12-01）
- Scope: Issue [#364](https://github.com/TomokiAkiyama06/personal-ai-workspace/issues/364)（Human の要望: Project に登録した Repository を 1 つだけ外したい。2026-12-01 の #285 の確認で、試しに登録した `clone-check-285`（`octocat/Hello-World`）を外せなかった）。この Decision は設計だけで、コードは承認の後の下の「PR の分け方」の PR で書く。Human は 2026-12-01 の作業 Session で、主な判断点（下の 1〜6 の推奨 A）に先に答えている。正式な承認は、この PR の Review の後に別に受ける。関係する既存の口:
  - `apps/backend/paw_backend/api/v1/projects.py`: `GET` / `POST /projects/{id}/repositories` だけで、外す Route はない。
  - `repositories/service.py`: `remove_repository` は既にあるが、HTTP に出していない。中身は Repository の行の物理削除で、Remote と全員の Checkout の行が `ON DELETE CASCADE` で消え、File は消さない。権限は `project.repo.add`。ほかに `purge_projects`（Decision 0028・0008 の 2）、`working_set_acl`、`scope_entries`。
  - `repositories/store.py`: `delete_repository`・`count_repositories`・`list_repositories`。
  - `repositories/directories.py`・`repositories/ssh.py`: `CheckoutDirectories`（`create` / `remove`）。
  - `repositories/paths.py`: `remove_directory`。`LocalCheckoutDirectories` が使う `shutil.rmtree`。
  - `apps/backend/deploy/ssh-git-wrapper/paw_git_wrapper.py`: `paw-dir/v1 mkdir|rmdir`。
  - Migration: `migrations/versions/0027_repository_registration.py`（`repositories`・`repository_remotes`・`repository_checkouts`）、`0085_task_working_set.py`（`task_repositories.repository_id` に FK なし）、`0040_memory_schema.py`・`0025_audit_events.py`（`repo_id` は FK のない UUID）。
  - `api/v1/tasks.py`・`api/v1/task_views.py`: Task の詳細と結果（Decision 0098）。
  - `orchestrator/authority.py`（`StoredTaskAuthority`）。
  - `authz/capabilities.py`・`authz/policy.py`。
  - `apps/web/src/projects/`。
- Supersedes（一部。下の推奨どおりに承認されたとき）:
  - [Decision 0017](0017-repository-registration-policy.md)（Approved）の 6 の表のうち、「削除」を `project.repo.add` で行う部分。下の 5 の新しい Capability `project.repo.remove` に置き換える。登録と Remote は `project.repo.add` のまま。
  - 0017 の 7 の 1 点目（「Repository の削除は登録の削除で、Repository・Remote・全員の Checkout の行を消す。Directory も消さない」）。この Decision の「外す」は、**Repository の行を消さずに「外した」印を付け**（下の 1）、**PAW が作った作業コピーだけを、その持ち主の Linux User として消す**（下の 2）。GitHub の Repository に触らないことは変えない（下の 7）。0017 の 7 の 2〜4 点目（Clone の途中の登録解除、Checkout の登録解除、Project の削除に伴う `purge_projects`）は変えない。
  - [Decision 0097](0097-managed-checkout-directory-over-ssh.md)（Approved）の 2 の Wrapper の `paw-dir/v1` の操作の表（`mkdir` / `rmdir`）に、操作を 1 つ足す（下の 2 の `rmtree`）。0097 の 5 の「後始末に `rm -r` を足す」を採らなかった理由（乗っ取られた Backend が User の Root の中の任意の Checkout を消せるようになる）は、この Decision で受け入れる危険として下の 2 とリスクで扱う。失敗した登録の後始末は、0097 のまま `rmdir` だけ。
  - 次は書き換えず、その中で作る:
    - [Decision 0004](0004-rbac-capability-and-audit-policy.md)（Owner / Admin は Member でなければ Project の中身を見ない）
    - [Decision 0008](0008-project-membership-and-lifecycle-policy.md)・[Decision 0028](0028-project-deletion-research-data.md)（Project の削除と 30 日の保留）
    - [Decision 0029](0029-per-user-git-runner-ssh.md)（`SshGitRunner` と Wrapper）
    - [Decision 0047](0047-task-execution-composition-and-task-end-effects.md)（本番の `TaskAuthority`）
    - [Decision 0049](0049-manual-write-reservation-release.md)（Manager と Owner / Admin が持ち、Step-up を求める Capability の前例）
    - [Decision 0066](0066-project-http-api.md)（Project の HTTP API の Guard）
    - [Decision 0094](0094-task-create-entry-open-points.md)（Task の作成の入口）
    - [Decision 0098](0098-read-only-task-result-api-and-screen.md)（Task の結果を読める人）
    - [REQUIREMENTS.md](../../REQUIREMENTS.md) の原文は書き換えない。「Project 削除に連動して Ubuntu local checkout を自動で削除しない。Local checkout の削除は別操作として実施する」の、その「別操作」の 1 つをここで決める。

## 背景

### 今の状態

- Web の Project の「リポジトリ」タブには「リポジトリを登録」しかなく、API も `GET` / `POST /projects/{id}/repositories` だけ。消せるのは Project ごとの削除（`begin-deletion`、30 日の保留の後に `purge_projects`）だけ。
- `RepositoryService.remove_repository` は 0017 の 7 のとおりに既にある。中身は `store.delete_repository` で行を物理的に消し、Remote と全員の Checkout の行は CASCADE で消える。しかし HTTP に出しておらず、Test 以外から呼ばれていない。

### 行を物理的に消すと、今のコードで起きること

`repositories` の行を参照する物は、FK のあるものとないものに分かれる。

- **FK あり（`ON DELETE CASCADE`）**: `repository_remotes` と `repository_checkouts` だけ（0027）。
- **FK なし**（「Task の履歴は登録より長く残る」ため。0085 の Docstring、`tasks/models.py`）:
  - `task_repositories`・`task_attempt_repositories`・`task_repository_writes`（0085）
  - Memory の `repo_id`（0040）
  - `audit_events.repo_id`（0025）
  - PR の記録（`task_attempt_repositories` から辿る。0190）

行を物理的に消すと、次のことが起きる。

- Task の詳細（`GET /tasks/{id}`、`api/v1/tasks.py`）は、Working Set の Repository を `task_views.repositories`（登録済みの行だけを読む）で引く。外した Repository は一覧から **黙って抜け**、名前・Branch・Review・PR の行が出なくなる。
- Task の結果（`GET /tasks/{id}/result`、Decision 0098）は、Working Set に一度でも入った Repository を今の ACL で読めるかを確かめる。登録がないと ACL がなく、Policy が `repo_acl_unresolved` で断る（`api/v1/tasks.py` の `get_task_result`）。その Repository を一度でも使った **過去の Task の結果は、誰にも見えなくなる**（403 `task_result_forbidden`）。安全側の動きだが、外しただけで記録が読めなくなる。

### 作業コピーについて分かっていること

- Managed Checkout（GitHub から Clone・新規（ローカル）・新規（GitHub）・他の Member の Checkout の作成）の Directory は、`<home>/<workspace_subdir>/<project directory>/<repository>` に PAW が作る。`git: ssh` の配備（Decision 0093）では、その User として Wrapper の `paw-dir/v1 mkdir` で作る（0097）。
- 既存のディレクトリの登録（`register_existing`）は、User が自分で作った Directory をそのまま登録する。
- 今の Wrapper が User の File を消せるのは、空の Directory の `rmdir` だけ。0097 の 5 は、乗っ取られた Backend の力を増やさないために `rm -r` を採らなかった。
- `LocalCheckoutDirectories`（Backend の User が Account と同じ配備）の `remove` は、既に `shutil.rmtree` を使う（失敗した登録の後始末）。
- `repository_checkouts` の行には、「PAW が作ったか」の印がない。分かるのは、Repository の `source`（`github_clone`・`existing_path`・`new_local`・`new_github`）と、登録した人（`created_by`）と、Checkout の持ち主（`user_id`）だけ。`existing_path` の Repository でも、他の Member の Checkout は `create_checkout` が PAW の Clone として作る。
- Task の Worktree は、`<home>/<workspace_subdir>/.paw-worktrees/<task>/<attempt>/<repository>/<node>`（`integration/layout.py`）にある。Checkout の `.git/worktrees` に繋がっている。

### 実行中の Task について分かっていること

- `StoredTaskAuthority`（0047）は、Tool の呼び出しのたびに Working Set を読み直す。登録のない Repository は Scope から **黙って外す**（`_LEFT_OUT`）。
- 実行中の Task の `target` を外すと、その Task は次の呼び出しから目的の Repository を失い、失敗するか、何もしないまま進む。

### その他の前提

- 権限: `project.repo.add` は Manager だけで、Owner / Admin の System Role には付かない（`authz/policy.py` の `_MANAGER_ONLY`）。Manager と Owner / Admin の両方が持ち、Step-up（Passkey）を求める前例が `project.task.write_reservation.release`（0049）。
- Repo Memory の取り出し: `RepoAclSource`（`memory/retrieval/protocols.py`）を本番で実装した物はまだない。今は Repo Memory は取り出されない。
- 「外す」の意味・作業コピーの削除・権限・取り消しは、要件にも Decision にもない。0017 の 7 は「登録の削除」を決めたが、上の過去の記録への影響は 0098 より前の判断だった。[AGENTS.md](../../AGENTS.md) の 14 に従い、ここで推奨を置いて承認を求める。

## 提案（全体の形。推奨どおりに承認されたとき）

```text
Web「リポジトリ」タブ → 外す（確認の Dialog。作業コピーを消すなら Repository 名を打つ）
   │  GET  .../repositories/{repo_id}/removal   … 何が起きるかの下見（使っている Task・消える作業コピー）
   │  POST .../repositories/{repo_id}/remove    … 実行（project.repo.remove・Audit REQUIRED・消すなら Step-up）
   ▼
1 つ目の Transaction（Project を FOR UPDATE、Repository を FOR UPDATE）
   ・終わっていない Task の今の Working Set にあれば 409（Task の一覧）
   ・repositories.removed_at / removed_by を付ける（行は残す）
   ・repository_remotes の行を消す（同じ URL をまた登録できる）
   ・Checkout の行は残し、PAW が作った物に「消す」印を付ける
   ▼
作業コピーの削除（Transaction の外。Checkout ごとに、その持ち主の Linux User として）
   ・PAW が作った Checkout だけ: Wrapper の paw-dir/v1 rmtree（記録した (st_dev, st_ino) と一致するときだけ）
   ・既存のディレクトリの登録の Directory は消さない
   ▼
2 つ目の Transaction: 済んだ Checkout の行を消す（消せなかった物は結果に出し、行を残す。同じ要求の繰り返しでやり直す）
GitHub の Repository・Issue・PR・Remote の Branch には何もしない
```

## 判断点（Human に答えてほしいこと）

各点に案と推奨を置く。番号で「1 は A」のように答えてほしい。1〜6 の A は、Human が 2026-12-01 の作業 Session で先に選んだ答え。

### 1. 登録の行をどうするか（物理削除か、外した印か）

- **A（推奨。Human の答え）: 行を消さず「外した」印を付ける。**
  - `repositories` に `removed_at`（timestamptz、NULL 可）と `removed_by`（users への FK、`ON DELETE SET NULL`。`created_by` と同じ）を足す。
  - 外した Repository は、今の登録として扱う読み出しのすべてから外す。
    - 一覧: `list_repositories`、`GET /projects/{id}`、Project の一覧の `repository_names`
    - 個別: `get_repository`（`RepositoryNotFoundError`）
    - 上限の数: `count_repositories`（外した物は 100 の上限に数えない）
    - Checkout の作成、Remote・ACL の変更
    - Task の Working Set に足すとき: `working_set_acl` が `None` を返す。新しい Task の対象にできない（Decision 0094 の作成も同じ口）。
    - Scope: `scope_entries` が `RepositoryNotFoundError` を返す。`StoredTaskAuthority` が今のとおり Scope から外す。
    - Repo Memory の取り出し: 将来の `RepoAclSource` も、外した物を返さない。
  - 過去の記録の読み出し（`task_views.repositories`、Task の結果の ACL）は、外した行も読む（下の 4）。
  - `repository_remotes` の行は 1 つ目の Transaction で消す。`uq_repository_remotes_project_id` が空くので、**同じ URL をまた登録できる**。
  - 名前の一意の Index（`uq_repositories_project_id_lower_name`）は、`WHERE removed_at IS NULL` の部分 Index に作り直す。同じ名前でまた登録できる。
  - 外した行は、Project が Deleted になったときに `purge_projects` が今のとおり消す（`project_id` での削除なので、印の有無に依らない）。
  - Migration で、App の Role に `removed_at`・`removed_by` の UPDATE の権限を足す（0027 の最小権限の形）。
  - 今の `remove_repository`（物理削除。HTTP に出していない）は、この形に置き換える。
- B: 0017 の 7 のとおり物理的に消す（今の `remove_repository` を HTTP に出すだけ）。悪い点: 背景のとおり、過去の Task の詳細から Repository が黙って抜け、Task の結果は誰にも読めなくなる（`repo_acl_unresolved`）。
- C: 行も Remote も Checkout の行も残し、状態だけを変える（Project の Archived のような「止めた」状態。戻せる）。悪い点: Remote の URL と Checkout の Path の一意の制約が残る。同じ URL・同じ Directory をまた登録するには先に戻す必要があり、Human の「同じ URL をまた登録できる」に合わない。

### 2. ディスク上の作業コピーを消すか（どれを、誰として、どう）

#### A（推奨。Human の答え）: PAW が作った作業コピーだけを消す

PAW が作った作業コピーだけを、**その Checkout の持ち主の Linux User として** 消す。既存のディレクトリの登録の Directory は消さない。

**どれが「PAW が作った」か**

- `repository_checkouts` に `managed`（boolean、NOT NULL）を足す。
  - `register_existing` が作る行だけを `false` にする。
  - `_create_managed`（Clone・新規）と `create_checkout`（他の Member の Clone）の行を `true` にする。
- 既にある行の値は、Migration で次のように決める: `NOT (repositories.source = 'existing_path' AND repository_checkouts.user_id = repositories.created_by)`。
  - 既存のディレクトリを登録した人が、自分の Checkout を外して `create_checkout` で作り直した場合だけは、本当は PAW が作った物でも `false` になる。これは消さない側の誤りなので、安全側にとどまる。
  - `created_by` が NULL（User の削除で `SET NULL`）の `existing_path` の Repository は、すべての行を `false` にする（消さない側に倒す）。

**消す範囲**

- 消すのは、その Repository の **全員の** `managed` の Checkout の Directory。
- `.paw-worktrees` の下の Task の Worktree は、この Decision では消さない。消すと Checkout の `.git/worktrees` が Directory を失うだけで、Wrapper の形（Root の 2 段下・`.` で始まらない名前）にも合わない。残った Worktree は使えなくなる。消すかは未決の 1。

**`git: ssh` の配備: Wrapper の `paw-dir/v1` に操作を 1 つ足す**

```text
paw-dir/v1 rmtree <path> <st_dev> <st_ino>
```

1. `<path>` の規則は `mkdir` / `rmdir` と同じ。Root のちょうど 2 段下で、2 つの成分は `[A-Za-z0-9][A-Za-z0-9._-]{0,254}`。`.` で始まらないので、`.paw-worktrees` やその外には届かない。外れれば 126。
2. Root から `O_DIRECTORY | O_NOFOLLOW` で 1 段ずつ開く。Project の Directory と Checkout の Directory が、その User の持ち物で `o+w` でないこと（`symlink`・`not_owner`・`world_writable`・`not_a_directory` は終了コード 1）。
3. 開いた Checkout の Directory の `fstat` の `(st_dev, st_ino)` が、引数（Backend が `ready` の時に記録した識別。0017 の 11）と一致すること。違えば 1 の `changed` で、**何も消さない**。差し替えられた Directory や、別の物を消さないため。
4. 開いた Directory の fd から、`dir_fd` と `O_NOFOLLOW` で中を辿って消す（`os.fwalk` の `follow_symlinks=False` の形）。Symbolic Link は Link 自体を消し、先を辿らない。
   - `st_dev` が違う Directory（Mount の境目）に出会ったら止め、1 の `mount_point` で残す。
   - 最後に Checkout の Directory を `unlinkat(AT_REMOVEDIR)` で消す。Project の Directory は消さない（0017 と同じ）。
5. 結果:
   - 既にない（Project の Directory ごとない場合を含む）: 0 の `absent`
   - 消せた: 0 の `removed`
   - 途中で消せない物が残った: 1 の `partial`。残りは持ち主が消す。
   - Log は 1 行で、Path を書かない（`accepted user=alice directory=rmtree` / `rejected user=alice reason=<理由>`）。

**Local の配備（`LocalCheckoutDirectories`）**

継ぎ目 `CheckoutDirectories` に `remove_tree(path, account, identity)` を足し、同じ手順を Backend の Process で行う（今の `remove_directory` の `shutil.rmtree` は使わない。識別の確認と `O_NOFOLLOW` の辿り方を揃える）。

**順番**

1. 1 つ目の Transaction で印を付ける。
2. Transaction の外で、Checkout ごとに消す。持ち主の Linux User が見つからない（`LinuxAccountUnavailableError`）、`ssh` に繋がらない、`changed` などは、その Checkout を「消せなかった」として残し、ほかは続ける。
3. 2 つ目の Transaction で、済んだ（`removed`・`absent`）Checkout の行を消す。
   - 消せなかった Checkout の行は残る。Path の一意の制約がその Directory を押さえたままになり、同じ Path への新しい登録（既存のディレクトリとしての登録など）と、消している途中で競合しない。
   - 同じ要求（下の 8 の `POST .../remove`）を繰り返すと、残った行だけをやり直す。

`managed` でない Checkout の行は、1 つ目の Transaction で消す。Directory には触らない。0017 の 7 の登録解除と同じ扱い。

#### 代替

- B: 作業コピーはどれも消さない（0017 の 7 のまま。持ち主が自分で消す）。悪い点: Human の答えと違う。PAW が作った Directory が全員の Home に残り、同じ名前でまた登録すると、Managed Checkout の Path が `exists` で止まる。
- C: 外す人の作業コピーだけを消し、他の Member の物は残す。悪い点: Human の答え（PAW が作った物を消す）と違う。外した後も他の Member の Home に使えない Directory が残る。他の User の File を Manager の操作で消さずに済む点は良い。この点は「Human に確かめてほしいこと」の 1 で確かめる。
- D: Wrapper に `rm -rf` に当たる、識別の確認のない操作を足す。悪い点: 差し替えた Directory や Mount の先まで消しうる。

### 3. その Repository を使っている Task があるとき

- **A（推奨。Human の答えを少し広げる）: 断る（409 `repository_in_use`）。**
  - 断る条件: 終わっていない Task（`queued`・`running`・`waiting`（承認待ちを含むすべての理由）・`paused`・`evaluating`）の、**今の** Working Set（`task_repositories` の `removed_at` のない行）にその Repository がある。
  - 応答: その Task を最大 20 件（ID・題名・状態）と全体の件数で返す。外したい人は、その Task を止めるか、Working Set から外してからやり直す。
  - 生きている Repository の書き込みの予約（`task_repository_writes` の解放されていない行）がある場合も、同じく断る（0049 の解放を先に）。
  - 確かめは 1 つ目の Transaction の中で、Project の行を `FOR UPDATE`、Repository の行を `FOR UPDATE` で Lock して行う。Task の作成・Working Set の変更・開始の Command（`start`・`resume`・`unblock`・`retry`・`restart`）は、同じ Transaction の中で Repository の行を `FOR SHARE` で読み、外した印を確かめる（実装の PR で足す。外す操作と同時に走っても、どちらかが先に決まる）。
  - Human の答えは「実行中・待ち・承認待ち」だった。`paused` も再開できる終わっていない状態なので、同じく断る側に入れた。
- B: 使っている Task を止めて（Cancel）外す。悪い点: Project の削除の `ProjectTaskStopper` のような安全な停止の流れが要る。Repository を外すだけの操作で、他の人の Task を止めることになる。
- C: 断らず外す（Task は次の呼び出しから Scope を失う）。悪い点: 背景のとおり、Task が黙って壊れる。

### 4. 過去の Task・PR・Memory・Audit の記録

- **A（推奨。Human の答え）: すべて残し、名前に「外した」の印を付けて見せる。外した Repository を含む Task は、やり直せない。**
  - Task の詳細の Repository の一覧は、外した Repository も今までどおり名前・Branch・Review・PR を出し、`removed: true` を足す。Web はその行と見出しの対象の Repository に「外した」の Badge を付ける。
  - PR の画面も同じ。PR の記録は `task_attempt_repositories` から辿るので、行は変えない。
  - Task の結果（0098）の「読める人」の判定は、外した行に残っている ACL で今までどおり行う（`repo_acl_unresolved` にしない）。外す前に読めた人は、外した後も読める。
  - 今の Working Set に外した Repository がある Task は、`retry`・`restart`・`resume`・`unblock`・`start` を 409 `repository_removed` で断る。Web はその Button を出さない（理由を添えて無効にする）。
  - Memory: Repo Memory の行（`repo_id`）は消さず、変えない。今は本番で取り出されない（背景）。将来の取り出しでも、外した Repository の物は出さない（1）。また登録した Repository は新しい ID になり、古い Repo Memory は繋がらない。繋ぎ直すかは未決の 2。
  - Audit: `audit_events` は変えない（AGENTS.md の 12）。
- B: 過去の記録から外した Repository を消す・隠す。悪い点: 記録の改変になり、Task の結果が読めなくなる。

### 5. 誰が外せるか・Audit

- **A（推奨。Human の答え）: 新しい Capability `project.repo.remove` を足す。**
  - 持つ人: Project の Manager と、System Role の Owner / Admin（0049 の `project.task.write_reservation.release` と同じく、`_MANAGER_ONLY` と管理者の集合の両方に入れる）。
  - `delegable=False`（Agent に渡さない）。Audit は `REQUIRED`（書けなければ断る）。
  - 作業コピーを 1 つでも消すときは、Passkey の Step-up を求める（0049 と同じ `require_passkey_step_up`）。`project.repo.add` より強い操作にするため。
  - Audit の Event は、Authorizer の判定の 1 件（`project.repo.remove`、`resource_id` = Repository の ID、`repo_id`）。0017 の 6 と同じく判定を記録し、結果は記録しない（`audit_events` に結果の列はなく、Schema を変えない）。結果（消した・消せなかった作業コピーの数）は Log の 1 行に Repository の ID と数だけを書き、Path と User 名は書かない。
  - Project は Active のときだけ（0017 の 6）。Archived なら 409 `project_not_active`。
  - Owner / Admin が Member でないときは、Decision 0066 の Guard（Member でなければ 403）と 0004 のため、Repository の一覧を読めない。Web で外せるのは、実際には Member の Manager と、Member でもある Owner / Admin。Member でない Owner / Admin は、ID を知っていれば API から外せる（0049 と同じ）。
- B: 今の `project.repo.add`（Manager だけ）のまま（0017 の 6）。悪い点: Human の答え（`project.repo.add` より強い権限）と違う。他の User の作業コピーを消す操作が、登録と同じ権限になる。
- C: Owner / Admin だけ。悪い点: 自分の Project の Manager が外せない。

### 6. 取り消し（保留期間）を持つか

- **A（推奨。Human の答え）: 持たない。すぐに外す。戻すには、もう一度登録する。**
  - また登録した Repository は新しい ID で、過去の Task とは繋がらない（過去の Task は、外した方の行を見せ続ける）。
  - 作業コピーを消すときは、確認の Dialog で Repository の名前を打たせる（Project の `begin-deletion` の `confirm_name` と同じ形。Server も `confirm_name` が名前と一致することを確かめ、違えば 422 `confirmation_mismatch`）。消す物がないときは、名前を打たせない確認だけにする。
- B: Project の削除のように 30 日の保留と「戻す」を持つ。悪い点: 戻す操作・期限の Job・保留中の表示が要り、Human の答えと違う。作業コピーを保留の後に消すなら、その間に持ち主が足した作業を消す危険が増える。

### 7. GitHub 側の Repository

- **A（推奨。Human の答え）: 何もしない。** GitHub の Repository・Issue・PR・Remote の Branch・Webhook に、読み書きとも触れない（0017 の 7・10、REQUIREMENTS の「GitHub Repository を自動で削除しない」と同じ。Backend は GitHub の削除の権限を持たない）。Web の確認の Dialog にも「GitHub の Repository は消えません」と書く。
- 代替はない（GitHub の Repository を消すことは、この Issue の範囲の外）。

### 8. API の形

- **A（推奨）: 下見の `GET` と、実行の `POST`。**
  - `GET /api/v1/projects/{id}/repositories/{repo_id}/removal`（`project.repo.remove`。読み取りだけで、何も変えない）。返すもの:
    - `blocking_tasks`: 3 の Task。最大 20 件と全体の件数。
    - `working_copies`: Checkout ごとの持ち主の `login_name`、`managed`、消す予定か。
    - `requires_confirm_name`・`requires_step_up`
    - Web はこれで Dialog を組み立てる。
  - `POST /api/v1/projects/{id}/repositories/{repo_id}/remove`。Body は `{"confirm_name": "<名前>"}`（作業コピーを消すときは必須）。返すもの:
    - 外した Repository（`removed_at` つき）
    - `working_copies`: Checkout ごとの `login_name` と結果（`removed`・`absent`・`kept`（`managed` でない）・`failed`（理由の語: `changed`・`partial`・`mount_point`・`ssh_unavailable`・`account_unavailable` など））
  - 既に外した Repository への同じ `POST` は、残った Checkout だけをやり直す（2 の順番の 3）。残りがなければ何もせず 200。
  - Error: 404 `repository_not_found`、409 `repository_in_use`（Task の一覧つき）、409 `project_not_active`、422 `confirmation_mismatch`、403 `step_up_required`・`step_up_method_insufficient`、503 `audit_unavailable`。
  - 確認の名前と Step-up を Body と Session で受けるため、0066 の `begin-deletion` と同じく `POST` の動詞の Route にした。
- B: `DELETE /api/v1/projects/{id}/repositories/{repo_id}`。悪い点: `confirm_name` を Body に置くと、`DELETE` の Body は扱いが揃わない（Proxy・Client）。Query に置くと Log に残る。やり直しの意味（既に外した物への `DELETE`）も分かりにくい。

### 9. Web の画面

- **A（推奨）: 「リポジトリ」タブの各行に「外す」を置く。** `project.repo.remove` を持つ人にだけ出し、Project が Active のときだけ使えるようにする。
  - 押すと下見を読み、確認の Dialog を出す。Dialog に出すもの:
    - 使っている Task があれば、その一覧と「先に止めるか Working Set から外してください」
    - 消える作業コピー（持ち主ごと）と、消えない物（既存のディレクトリ）
    - 「GitHub の Repository は消えません」
    - 作業コピーを消すときは、名前の入力と Step-up
  - 外した後は一覧から消え、結果（消せなかった作業コピー）を Toast と Dialog の続きに出す。
  - Task と PR の画面の「外した」の Badge（4）。
  - 見た目は PAW-060 の Design canvas に沿う。canvas には外す Dialog の Artboard がないので、Web の PR の前に、`PRepoRegister`・`PProjectLifecycle`（`begin-deletion` の名前の入力）に倣った提案の Artboard を canvas の追加案の Page に足し、Human の確認を受ける。Web の PR は Human の目視の確認の後に Merge する。
- B: 「設定」タブの下の「危険な操作」にまとめる。悪い点: 行ごとの操作と離れ、どの Repository かを選び直す手間が増える。

## PR の分け方

1. この Decision（docs だけ）。
2. 承認の後 — Backend の Schema と Service:
   - Migration: `repositories.removed_at`・`removed_by`、名前の部分 Index、`repository_checkouts.managed` と既存の行の値、権限
   - `project.repo.remove` の Capability と Policy
   - `RepositoryService.remove_repository` の置き換え（1・3・5・6）
   - 読み出しの絞り込み（1）と過去の記録の読み出し（4）
   - Task の開始の Command の検査（3・4）
   - 作業コピーはまだ消さない（`managed` の Checkout の行も残す）。
3. Wrapper の `paw-dir/v1 rmtree` と `CheckoutDirectories.remove_tree`（2）。Wrapper の単体の Test と、本物の Wrapper を偽の `sshd` の後ろに置いた往復の Test（0097 と同じ形）。配備の手順書（Wrapper の更新）。
4. HTTP: 下見と実行の Route、Step-up、Error の対応（8）。Task の詳細の `removed`（4）。
5. Web: canvas の提案の Artboard を Human が確かめた後、「外す」の Dialog・Badge・やり直しの Button の無効化（9）。Human の目視の確認の後に Merge する。

2〜4 は順に積む（Backend の 3 つは Merge Ready まで進め、Human の Merge の判断を受ける）。

## Test の方針（実装の PR）

- Service（PostgreSQL）:
  - 外した後は一覧・個別・上限・`working_set_acl`・`scope_entries` から消える。
  - 同じ名前・同じ URL でまた登録できる。
  - 過去の Task の詳細と結果は外す前と同じに読める。
  - 終わっていない Task の今の Working Set にあれば 409 で、何も変わらない。Working Set から外した（`removed_at` のある）だけの Task は妨げない。
  - 外した Repository を含む Task の `retry`・`restart` などが 409 `repository_removed`。
  - 外す操作と Task の作成を同時に走らせ、どちらかだけが通る。
  - Project が Deleted になれば `purge_projects` が外した行も消す。
- Capability: Manager・Owner / Admin は持ち、Contributor・Viewer・Agent は持たない。Audit が書けなければ断る。
- 作業コピー:
  - `managed` の Checkout だけが消える。既存のディレクトリは残る。
  - 記録した識別と違う Directory（差し替え）は `changed` で何も消さない。
  - 中の Symbolic Link の先（Root の外の File）が残る。
  - Mount の境目で止まる。
  - 失敗した Checkout の行が残り、同じ `POST` でやり直せる。
  - Migration の `managed` の値（`existing_path` の登録者の行が `false`）。
- Wrapper: Path の規則（2 段下以外・`.` で始まる名前・`..`）が 126。Root の外に届かない。
- HTTP: 下見が何も変えない。`confirm_name` の違いが 422。Step-up がないと 403。Member でない人は 403（0066）。

## 未決（この Decision では決めない）

1. `.paw-worktrees` の下の、外した Repository の Task の Worktree を消すか（今は残す。2）。
2. また登録した Repository に、外した方の Repo Memory を繋ぎ直すか（今は繋がない。4）。
3. 外した Repository の行を、Project が残っている間にいつか物理的に消すか（今は Project の削除まで残す）。
4. 2 の削除の途中で Process が死んだときに、残った Checkout を自動でやり直す Sweep を持つか（今は同じ `POST` の繰り返しだけ）。

## Human に確かめてほしいこと（Decision の外の前提）

1. 2 の A では、Manager の操作で **他の Member の Home の作業コピーも** 消える（その Member の Linux User として）。Push していない Commit や、Commit していない変更があっても消える。Dialog に持ち主ごとに出すだけで足りるか。または、他の Member の物は残す（2 の C）か、Push していない作業がある Checkout は消さずに `failed`（`unpushed`）にするか。
2. 3 で、Human の答え（実行中・待ち・承認待ち）に `paused` を足した。再開できる Task を残すためだが、これでよいか。
3. 5 で、作業コピーを消すときだけ Passkey の Step-up を求める。消さないとき（既存のディレクトリだけ）にも求めるか。
4. 2 の Wrapper の `rmtree` は、乗っ取られた Backend が、記録した識別と一致する Managed Checkout を消せる力を Wrapper に足す（0097 の 5 で避けた物）。識別の一致・Root の 2 段下・Mount の境目で止まる、の 3 つの制限でよいか。

## リスク

- 作業コピーの削除は戻せない。名前の入力・Step-up・下見の一覧で防ぐが、Push していない作業は失われる（Human に確かめてほしいことの 1）。
- `managed` の既存の行の値は推定である（2）。誤りは消さない側に倒した。
- Wrapper の新しい力（2）。乗っ取られた Backend は、DB の識別と一致する Managed Checkout を消せる。DB も乗っ取られていれば、Root の 2 段下の任意の Directory の識別を読んで消せる（識別は Backend の User が `lstat` で読めるため）。0097 の前は Backend が同じことを `rmtree` でできた（Local の配備では今もできる）ので、`git: ssh` の配備の守りを 0097 の前に近づける。
- 外す操作と Task の開始の競合は、Repository の行の Lock で防ぐ（3）。Lock の取り方を誤ると、外した後に Task が始まる。Test で同時に走らせて確かめる。
- 消せなかった作業コピーの行が残り続ける（2）。結果に出し、繰り返しで消せるようにした。

## 承認後の扱い

承認されたら、Status を Approved とし、承認の内容を Approval の行と末尾の「承認時の決定」に記録する。README の表の行の状態を変え、0017・0097 の行は書き換えない。
方針を変えるときは、この Decision を書き換えず、新しい Decision から `Supersedes` する。

## 承認時の決定（2026-12-01）

Human は作業 Session（Claude Code）の質問の Dialog で次のとおり答えた。

- 判断点 1〜6: すべて推奨（A）。1 は行を消さずに外した印を付ける、2 は PAW が作った作業コピーだけを消して既存のディレクトリは消さない、3 は使っている Task があれば断る、4 は過去の記録を名前と「外した」の印で残してやり直しは断る、5 は Manager 以上（Owner / Admin を含む）で Audit に記録する、6 は保留期間を持たずにすぐ外し、作業コピーを消すときは名前を打たせる。7（GitHub に触らない）・8（API）・9（Web）・PR の分け方は推奨どおり。
- 「Human に確かめてほしいこと」の 1: **Dialog に持ち主ごとに出すだけで足りる。** 2 の A のとおり、他の Member の作業コピーも、Push していない Commit や Commit していない変更があっても消す。下見（8）と確認の Dialog（9）は、消える作業コピーを持ち主ごとに出す。2 の C（他の Member の物は残す）と、`unpushed` で残す案は採らない。
- 2: 断る条件に `paused` を足す（推奨どおり）。
- 3: Passkey の Step-up は、作業コピーを消すときだけ求める（推奨どおり）。
- 4: Wrapper の `rmtree` を、識別の一致・Root の 2 段下・`O_NOFOLLOW`・Mount の境目で止まる、の制限つきで足す（推奨どおり）。
