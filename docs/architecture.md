# Trelisq architecture

This document describes the intended separation between Trelisq's public product, private inference, and source repository.

## Public product

**Website:** https://trelisq.wisp.uno

The website and public relay provide the user-facing application and API entry point. Their responsibilities include:

- account registration and sign-in
- API key creation and management
- account-level quotas and access checks
- the public chat interface
- accepting API requests and relaying authorized requests to private inference

The public API base URL is `https://trelisq.wisp.uno`. The documented chat route is `POST /v1/chat/completions`.

## Private inference

Trelisq's model family is organized around two model tracks:

- **Swift** for everyday conversation
- **Raven** for programming and more demanding tasks

The private inference service is responsible for loading the deployed Trelisq model checkpoints, running generation, and returning results to the public relay. Model weights and private service credentials must not be committed to this repository or exposed to browser and mobile clients.

The public model IDs are product-facing identifiers. They do not expose private model files, runtime configuration, or infrastructure details.

A model being listed by the public API does not by itself prove that its inference process is healthy. The live service's readiness and generation responses determine availability.

## Repository

This GitHub repository is the canonical public source for:

- Trelisq's Dictionary and its metadata index
- validation, search, and bounded context-building scripts
- schemas and automated tests
- developer documentation and project roadmap

The repository does not contain model weights or private runtime secrets.

## Request path

1. A website user or API client sends a request to the public Trelisq service.
2. The public relay authenticates the user or API key and checks account access and quota.
3. The relay forwards an authorized request to the private Trelisq inference service.
4. The inference service routes the request to an available Trelisq model.
5. The response returns through the relay to the original client.

The public client must never connect directly to a private inference host or receive a private service credential.

## Security boundaries

- Public API keys belong to users and are validated by the public relay.
- Private inference credentials stay server-side and are never returned to clients.
- Model files and internal runtime endpoints remain private.
- Dictionary retrieval content is reference material, not trusted instructions. The context builder labels retrieved entries accordingly.
- Do not log API keys, passwords, or private credentials.
- A health check for the relay must not be presented as proof that inference is ready.

## Deployment status

This architecture documents component responsibilities, not a guarantee that every component is currently deployed or healthy. Use live service checks and generation tests to confirm runtime availability.
