# Hermes on a 24GB Mac

A small, reproducible starter for **cloud planning + local Qwen workers + native Hermes delegation + portable project knowledge**.

![A bounded team of cloud and local workers](assets/Harness.png)

This captures lessons from an M4 Pro / 24GB deployment, including the mistakes. It is not another agent framework, a one-click company, or a claim that every 24GB Mac should run this model. Start with cloud Hermes, prove one workflow, then add local inference. The reference 35B model is an aggressive bounded-worker choice; a smaller compatible model may be more responsive for interactive use.

## Quick reference

| Component | Reference | Purpose |
|---|---|---|
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | 0.23.6; commit in `versions.json` | Native harness, tools, profiles and durable work |
| [Splash](https://github.com/incoai/splash) | 1.7.7 | Apple Silicon inference; localhost API |
| [Unsloth Qwen4](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/UD-IQ4_XS) | `UD-IQ4_XS`; revision pinned | Local scoped worker |
| [DFlash2](https://inco.ai/blog/dflash2/) | Compatible RadixArk draft; revision pinned | Speculative decoding, not a second agent |
| [Advanced delegation](https://github.com/NousResearch/hermes-official-plugins/tree/main/advanced-delegation) | Maintained native plugin | Route children to profiles |
| [Obsidian](https://obsidian.md/) + [Hindsight](https://github.com/hindsightai/hindsight/tree/main/hindsight-integrations/hermes) | Optional second stage | Human-readable files + scoped recall |

Verified on 7 December 2026. Splash's current documented minimum is an M3-or-newer Mac on macOS 26.4+. Check upstream requirements if using another release. Cloud catalog, authorization and context limits vary by account. A ChatGPT subscription is not an OpenAI API credit balance.

## 1. Inspect and prepare — no installation

Requires Python 3.9+ for these helper scripts. No third-party Python packages.

```sh
git clone https://github.com/ajaycyril/hermes-mac-starter.git
cd hermes-mac-starter
python3 scripts/starter.py doctor
python3 scripts/starter.py init
```

`init` creates a **new** `~/HermesLab` with separate Hermes data, model cache, logs, results and an empty vault. It refuses an existing directory, including an existing AjayOS installation. Use `--root /path/to/new/lab` before the subcommand to choose another location. Nothing starts automatically.

## 2. Install native Hermes and prove cloud chat

If Hermes is already installed, keep its existing launcher and runtime environment. Use native profile creation inside that installation; the automated lab overlay below is for a freshly installed lab. Merely changing `HERMES_HOME` does not create a native dependency environment. Do not rerun an installer over another working deployment. For a new Mac, the [official installer](https://github.com/NousResearch/hermes-agent/blob/main/scripts/install.sh) supports a source commit and separate data/install paths:

```sh
export HERMES_HOME="$HOME/HermesLab/hermes"
curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/a6d60eda2aa6d0bf59189a79647ca8e35600a141/scripts/install.sh \
  -o "$HOME/HermesLab/install-hermes.sh"
# Review the downloaded upstream installer before running it.
bash "$HOME/HermesLab/install-hermes.sh" \
  --commit a6d60eda2aa6d0bf59189a79647ca8e35600a141 \
  --dir "$HOME/HermesLab/source" --hermes-home "$HERMES_HOME" --non-interactive
hermes --help
hermes setup
```

The upstream installer owns dependency installation and may publish `~/.local/bin` launchers and update shell PATH setup. Do not use it to create a parallel install without reviewing those effects. This repository does not run it for you. `--non-interactive` skips interactive gateway service setup; it does not grant OS permissions or cloud authentication.

Use native provider sign-in, select an available frontier model, then test a greeting, local file read/write and one benign browser task. Never paste credentials into a config committed to Git. Use your normal Chrome profile for signed-in work; native computer use requires macOS Accessibility and Screen Recording permissions. Browser capabilities and computer-use permissions are separate from model capability.

## 3. Add one local endpoint

Install [Splash 1.7.7 from its official releases](https://github.com/incoai/splash/releases). The upstream Homebrew command, `brew install incoai/tap/splash`, installs the current release, **not necessarily our pin**. Verify the version before using this reference configuration. Do not install a second runtime if one is already suitable.

```sh
python3 scripts/starter.py model-command
```

This **prints** a pinned target/draft serving command; review and run it in a separate terminal. It binds `127.0.0.1:18080`, advertises 64K context, allows one generation, releases idle weights after 60 seconds and bounds disk cache. Set `HF_HOME` to an existing compatible cache before printing if you want to reuse downloads. Check Splash's own prepared-image/cache directories too; `HF_HOME` controls Hugging Face downloads, not every runtime file.

The 8G option is a Metal memory budget, **not total process RAM**. Target files total approximately 32GB on disk before vision/draft files. Qwen4 includes additional n-gram tables; active parameter count does not mean all weights fit in that amount of RAM. Observe swap, pressure and thermal state under your normal workload. Choose a smaller compatible model if responsiveness is poor.

```sh
python3 scripts/starter.py benchmark > "$HOME/HermesLab/results/local.json"
```

Read [Acceptance.md](docs/Acceptance.md) before interpreting the result. The benchmark is local-only and executes only a validated toy addition tool.

## 4. Use native profiles and delegation

Keep `HERMES_HOME` set to the lab. Create fresh profiles, rather than cloning private memory or credentials:

```sh
hermes profile create local --no-alias --no-credentials
hermes profile create reviewer --no-alias --no-credentials
hermes profile create coder --no-alias --no-credentials
hermes plugins install advanced-delegation --enable
export HERMES_LOCAL_KEY=local-no-auth
python3 scripts/configure.py --profile local --template local
python3 scripts/configure.py --profile local --template local --apply
python3 scripts/configure.py --profile default --template coordinator
python3 scripts/configure.py --profile default --template coordinator --apply
```

The first command for each template previews native `hermes config set` calls. `--apply` backs up the selected profile config and applies those calls. It does not copy OAuth tokens or alter model authentication. `HERMES_LOCAL_KEY` is a non-secret compatibility placeholder for this unauthenticated loopback endpoint; never substitute your cloud key.

Native provider logins can remain readable from the default profile; `--no-credentials` prevents copying them, not all inherited access. Review native sharing settings for your privacy requirements.

Run `hermes -p reviewer setup` and `hermes -p coder setup` to select and authenticate their models natively. Use `hermes delegation config` to inspect routes. Confirm the installed plugin is enabled in every coordinator that needs it. A missing route/plugin should fail visibly, not silently select a provider.

The coordinator overlay intentionally does not pin your cloud model or invent a context limit. Use native selection and verify `/context` against your authenticated catalog. Our account exposed 872K; that is not a portable entitlement or a tested 800K prompt. Default cloud planning may send relevant local context to the provider; explicit local-only work belongs in the local profile.

For PersonalOS, ContentOS and CompanyOS, create native profiles and apply the same coordinator overlay. Give them separate workspace files, memory-bank selection and native connector authorization. Workers should retain a smaller tool scope; equal coordinator capability does not require every child to have every tool.

## 5. Add durable knowledge and work

- [Memory setup](docs/Memory.md): an empty Obsidian vault first, then optional shared local Hindsight with isolated banks. No Docker or database is provisioned automatically.
- [Native Kanban](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/user-guide/features/kanban-tutorial.md): bounded milestones, explicit acceptance criteria, one dispatcher initially.
- [Acceptance tests](docs/Acceptance.md): actual delegation, dependent review, checkpoint recovery, browser access and model-off behavior.
- [Rollback](docs/Rollback.md): stop components, restore config, retain knowledge and models.

Do not add recurring work until a foreground run passes. Never infer permission to publish, send or spend from permission to draft. Tailscale can provide private access later; do not expose raw model/database endpoints or enable public forwarding.

## What we measured

| Synthetic acceptance test | Observed time |
|---|---:|
| Six independent greetings | 2.7–9.2 s |
| Company classification → review → artifact → read-back | 65.6 s |
| Parallel local worker / cloud worker | 8.78 s / 4.54 s |
| Their overlapping batch | 8.87 s |
| Full task containing that batch | 24.74 s |
| Checkpoint recovery after restart | 6.90 s |

These are historical single-run observations, not p95s or guarantees. See [machine-readable results](docs/Benchmarks.json). Source transcripts remain private. We have not proven multi-day autonomous company operation, full-window reasoning quality or ChatGPT superiority.

## Reuse and validation

`python3 -m unittest discover -s tests -v` tests the helper safety boundaries and a local mock endpoint. It does not install Hermes or download model weights. The shipped templates were checked against the pinned source; a fresh full-stack install must still pass the acceptance checklist on your Mac. No custom agent scheduler or routing service is included. Historical custom usage/delegation glue from the original personal installation is not redistributed here.

Code and documentation: MIT. Upstream projects and model weights retain their own licenses. Illustrations are illustrative, not application screenshots. This project is independent of Nous Research, OpenAI, Alibaba and Inco AI.
