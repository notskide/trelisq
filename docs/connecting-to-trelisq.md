# connect to Trelisq

this guide explains how to call the public Trelisq API from your own project.

- **Website and API base URL:** https://trelisq.wisp.uno
- **Chat endpoint:** `POST /v1/chat/completions`
- **Authentication:** Trelisq API key in the Bearer authorization header

Create or manage your API key through the Trelisq website. Do not put private service credentials in a client app or public repository.

## 1. model IDs

The public API uses these Trelisq model IDs:

| Model ID | Intended use |
|---|---|
| `trelisq-swift` | Everyday conversation |
| `trelisq-raven` | Programming and more demanding tasks |

The IDs identify Trelisq model offerings. A model may be listed even when its inference service is temporarily unavailable; check the response from the live API rather than assuming availability.

Model weights and private inference infrastructure are not part of this public repository.

## 2. set your API details

Keep your API key in an environment variable or a server-side secret manager.

~~~sh
export TRELISQ_API_BASE_URL="https://trelisq.wisp.uno"
export TRELISQ_API_KEY="YOUR_TRELISQ_API_KEY"
~~~

Do not commit a real API key. Do not place a private API key in browser JavaScript, a mobile app bundle, or any other client-side code.

## 3. Python example

This example uses Python's standard library.

Save as `trelisq_example.py`:

~~~python
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = os.environ.get("TRELISQ_API_BASE_URL", "https://trelisq.wisp.uno").rstrip("/")
API_KEY = os.environ["TRELISQ_API_KEY"]


def ask_trelisq(message: str, model: str = "trelisq-swift") -> str:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": message}],
        "stream": False,
    }
    request = Request(
        f"{BASE_URL}/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=90) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Trelisq API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Trelisq API: {exc.reason}") from exc

    try:
        return result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("Trelisq returned an unexpected chat response.") from exc


if __name__ == "__main__":
    print(ask_trelisq("Hello, Trelisq!"))
~~~

Run it with:

~~~sh
python trelisq_example.py
~~~

## 4. JavaScript / Node.js example

This uses the built-in `fetch` API available in modern Node.js. Run it in a trusted server-side environment.

Save as `trelisq-example.mjs`:

~~~javascript
const baseUrl = (process.env.TRELISQ_API_BASE_URL || "https://trelisq.wisp.uno").replace(/\\/$/, "");
const apiKey = process.env.TRELISQ_API_KEY;

if (!apiKey) {
  throw new Error("Set TRELISQ_API_KEY first.");
}

async function askTrelisq(message, model = "trelisq-swift") {
  const response = await fetch(baseUrl + "/v1/chat/completions", {
    method: "POST",
    headers: {
      Authorization: "Bearer " + apiKey,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      model,
      messages: [{ role: "user", content: message }],
      stream: false,
    }),
  });

  const result = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      "Trelisq API returned HTTP " + response.status + ": " +
      (result?.error?.message ?? "Unknown API error")
    );
  }

  return result.choices?.[0]?.message?.content ?? "";
}

console.log(await askTrelisq("Hello from Node.js!"));
~~~

Run it with:

~~~sh
node trelisq-example.mjs
~~~

## 5. quick test with curl

~~~sh
curl "https://trelisq.wisp.uno/v1/chat/completions" \
  -H "Authorization: Bearer $TRELISQ_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "trelisq-swift",
    "messages": [{"role": "user", "content": "Hello, Trelisq!"}],
    "stream": false
  }'
~~~

The request uses a chat-completions message format. The public relay authenticates the API key and applies account-level access and quota rules before forwarding an allowed request to private inference.

## 6. available endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Check the public API service |
| GET | `/v1/models` | List model IDs exposed by the API |
| POST | `/v1/chat/completions` | Send a chat request |

The live service response is authoritative for current availability and supported request options.

## 7. errors and availability

The API may return an error when authentication fails, a model is unavailable, a request is invalid, or an upstream inference service cannot complete the request. Check the HTTP status and returned error message.

A successful health check only confirms that the public API service is reachable; it does not guarantee that every model is ready to generate.

## security tips

- never publish your API key in source code, screenshots, public issues, or a public repository.
- store keys in environment variables or your platform's secret manager.
- never put a private key in browser or mobile client code; route requests through your own server.
- do not share private service credentials.
- use only the API options documented by the live Trelisq service.

## about trelisq-link

These examples call the HTTP API directly, so developers can integrate without a client library. A dedicated `trelisq-link` SDK could wrap the same interface later with retries and clearer errors.
