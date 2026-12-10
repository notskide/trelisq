# Trelisq

yoo, welcome to Trelisq.

Trelisq is an AI assistant project built around its own model family, its own knowledge collection, and a service that people can use through the web or API.

The project has two model tracks:

- **Trelisq Swift** — the everyday conversational model.
- **Trelisq Raven** — the more capable model for programming and other demanding tasks.

The model weights are kept out of this public repository. This repository contains the knowledge system, retrieval tools, schemas, tests, and developer documentation.

## use Trelisq

- **Website:** https://trelisq.wisp.uno
- **API base URL:** https://trelisq.wisp.uno
- **Chat endpoint:** `POST /v1/chat/completions`
- **API guide:** [Connect to Trelisq](docs/connecting-to-trelisq.md)

The public website handles the user-facing experience, accounts, API keys, and account quotas. Requests are relayed to Trelisq's private inference service. The public API exposes Trelisq model IDs; model weights and private inference infrastructure are not published here.

A model ID being listed does not guarantee that its inference service is currently available. Availability depends on the live deployment.

## what's in here?

- **Trelisq Swift:** the everyday model track.
- **Trelisq Raven:** the advanced model track for coding and demanding tasks.
- **Trelisq's Dictionary:** notes and references about AI, model development, training, retrieval, tools, safety, and related topics.
- **search and context tools:** scripts that find useful entries and prepare relevant information for inference.
- **developer docs:** API usage, architecture, and project roadmap.

## repo map

- `knowledge/` contains the Dictionary and its index
- `scripts/` contains validation, search, and context-building tools
- `schemas/` contains the format used for Dictionary entries
- `docs/` contains architecture, API usage, and roadmap documentation
- `.github/workflows/` contains automated checks

## the Dictionary

there are **82 indexed topics** in the Dictionary right now. each topic has its own Markdown file with an ID, summary, tags, related topics, sources, and a review status.

it's a growing collection of references, not an all-knowing encyclopedia. new entries start as `draft` until their sources and important claims have been checked.

adding something to the Dictionary does not train a model. it gives the retrieval system information it can find and pass to the inference service as reference material.

## try the tools

run these from the repo's root folder:

```bash
python scripts/validate_knowledge.py
python scripts/search_knowledge.py --query "How does retrieval-augmented generation work?"
python scripts/search_knowledge.py --query "quantization memory" --limit 5
python scripts/search_knowledge.py --query "privacy" --tag security
```

### preparing context for inference

the context builder looks for relevant Dictionary entries, keeps their IDs and source links, flags draft material, and stays within a character limit.

```bash
python scripts/context_builder.py --query "How does retrieval-augmented generation work?" --limit 4 --max-chars 6000
python -m unittest discover -s scripts -p "test_*.py" -v
```

these scripts prepare reference context. they do not generate chat responses by themselves; a Trelisq inference service handles generation.

## model and deployment notes

- Swift and Raven are Trelisq's model tracks and public API model IDs.
- Model weights are not stored in this repository.
- The public API relay and website are hosted at [trelisq.wisp.uno](https://trelisq.wisp.uno).
- Private inference services are separate from the public website and relay.
- Live model availability can change with deployment status; check the API's model listing and service status before relying on a model.

See the [architecture](docs/architecture.md), [API guide](docs/connecting-to-trelisq.md), and [roadmap](docs/ROADMAP.md) for more.

## a few things i care about

- **sources matter.** knowledge entries should link to where the information came from.
- **don't make stuff up.** confirmed facts, guesses, and examples should be kept separate.
- **keep it manageable.** small changes that can be tested are better than huge mystery updates.
- **be realistic about compute.** Trelisq needs to work with the resources we can actually get.
- **be honest about progress.** if something is experimental or not online yet, just say so.

## what's next?

the work ahead includes connecting retrieval to the private inference service, improving model quality, evaluating responses, and making the service reliable under real usage.

## contributing

if you want to help out, check [CONTRIBUTING.md](CONTRIBUTING.md).

## infrastructure acknowledgement

Trelisq is grateful to [ASCS Cloud](https://cloud.ascsonoway.com/) for providing cloud credits to support the project's infrastructure work. special thanks to Addison and the ASCS Cloud team for backing the project.

ASCS Cloud is a small, independent provider, so occasional service interruptions may happen. uninterrupted uptime is not guaranteed.
