# Readable knowledge, scoped memory

Open the prepared `vault` directory in [Obsidian](https://obsidian.md/). Keep Personal, Content, Company and Research hubs with readable topic names. A project folder should contain an overview, source notes, decisions, drafts and a checkpoint. Store source URLs and dates. Graph links should describe meaningful relationships; filenames need not be generated IDs.

Start with Markdown alone. Then use the maintained native plugins:

```sh
hermes plugins install obsidian --enable
hermes plugins install hindsight
hermes memory setup
```

Run with the intended `HERMES_HOME` and `-p PROFILE` as explained in the main guide. Plugin enablement alone does not activate a memory provider: the native setup writes `memory.provider`.

For several bots, configure one local external Hindsight service shared through isolated banks, rather than starting an embedded database per bot. Use the [Hindsight Hermes integration](https://github.com/hindsightai/hindsight/tree/main/hindsight-integrations/hermes) and its current setup instructions. It supports local embedded and local external modes; Docker is not intrinsically required. This starter does not provision a database or credentials for you.

`configs/memory-plan.json` is the design reference, **not** a Hindsight config file to copy. It documents four banks, bounded recall and reviewed retention. Configure service-level authorization separately; a bank name alone is not an access-control boundary.

A local database may still use a cloud model for processing or recall workflows. Audit the configured provider before ingesting sensitive material. Local worker routing does not undo disclosure to a cloud coordinator. Use a truly local-only conversation when that boundary matters.

For Notion, authorize every profile through its native OAuth flow. Never copy another application's connector tokens. ChatGPT connectors and private ChatGPT memories are not automatically inherited by Hermes. Import only intentionally exported content with provenance and consent.

Review proposed skills/procedures before retaining them. This can improve repeated workflows; it does not train model weights or prove automatic improvement.
