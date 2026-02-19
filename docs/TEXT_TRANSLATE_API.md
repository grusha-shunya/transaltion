# Text Translation API

Two endpoints for Indian language text translation using the fine-tuned NLLB model.

## Endpoints

### POST `/api/v1/translate-text`

Translate text between supported Indian languages.

**Request (JSON body):**

| Field         | Type   | Required | Description                                    |
|---------------|--------|----------|------------------------------------------------|
| `text`        | string | yes      | Text to translate (1–32,000 chars)             |
| `source_lang` | string | yes      | Source language code (e.g. `en`, `hi`, `doi`)  |
| `target_lang` | string | yes      | Target language code (e.g. `hi`, `bn`, `kok`) |

**Example:**

```bash
curl -X POST http://localhost:8000/api/v1/translate-text \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello, how are you?", "source_lang": "en", "target_lang": "hi"}'
```

**Response:**

```json
{
  "status": "success",
  "source_lang": "en",
  "target_lang": "hi",
  "source_text": "Hello, how are you?",
  "translated_text": "नमस्कार, आप कैसे हैं?",
  "processing_time_ms": 72.7,
  "source_proxy": null,
  "target_proxy": null
}
```

**Proxy routing example** (Dogri is not directly supported, routed via Hindi):

```bash
curl -X POST http://localhost:8000/api/v1/translate-text \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello, how are you?", "source_lang": "en", "target_lang": "doi"}'
```

```json
{
  "status": "success",
  "source_lang": "en",
  "target_lang": "doi",
  "source_text": "Hello, how are you?",
  "translated_text": "नमस्कार, आप कैसे हैं?",
  "processing_time_ms": 65.6,
  "source_proxy": null,
  "target_proxy": "Dogri is not directly supported; using Hindi (hi) as proxy — Closely related to Hindi, Western Pahari branch"
}
```

---

### GET `/api/v1/supported-languages`

List all source/target languages accepted by the translate-text endpoint.

**Example:**

```bash
curl http://localhost:8000/api/v1/supported-languages
```

**Response structure:**

```json
{
  "supported": [ ... ],
  "fine_tuned": [ ... ],
  "proxied": [ ... ],
  "total_supported": 32,
  "total_proxied": 25,
  "total_accepted": 57
}
```

Each entry in `supported` and `fine_tuned`:

| Field       | Description                         |
|-------------|-------------------------------------|
| `code`      | Language code to use in API calls   |
| `name`      | Human-readable language name        |
| `nllb_code` | Internal NLLB token                 |
| `family`    | Language family                     |
| `type`      | `native` or `fine_tuned`            |

Each entry in `proxied`:

| Field        | Description                                  |
|--------------|----------------------------------------------|
| `code`       | Language code to use in API calls             |
| `name`       | Human-readable language name                  |
| `proxy_code` | Code of the supported language used as proxy  |
| `proxy_name` | Name of the proxy language                    |
| `reason`     | Why this proxy was chosen                     |
| `type`       | `proxied`                                     |

---

## Language Categories

### Native NLLB (24 languages)

| Code  | Language            | Code  | Language          |
|-------|---------------------|-------|-------------------|
| `en`  | English             | `te`  | Telugu            |
| `hi`  | Hindi               | `ta`  | Tamil             |
| `bn`  | Bengali             | `kn`  | Kannada           |
| `mr`  | Marathi             | `ml`  | Malayalam         |
| `gu`  | Gujarati            | `sat` | Santali           |
| `ur`  | Urdu                | `mni` | Meitei (Manipuri) |
| `or`  | Odia                | `sa`  | Sanskrit          |
| `pa`  | Punjabi             | `bho` | Bhojpuri          |
| `as`  | Assamese            | `mag` | Magahi            |
| `mai` | Maithili            | `awa` | Awadhi            |
| `kas` | Kashmiri            | `hne` | Chhattisgarhi     |
| `ne`  | Nepali              | `sd`  | Sindhi            |

### Fine-Tuned (8 languages)

| Code  | Language    | Code  | Language  |
|-------|-------------|-------|-----------|
| `brj` | Brajbhasha  | `lmn` | Lambadi   |
| `kfa` | Kodava      | `phr` | Pahari    |
| `kht` | Khamti      | `tcy` | Tulu      |
| `kok` | Konkani     | `kru` | Kurukh    |

### Proxied (25 languages)

These are accepted by the API but translated via their closest supported relative:

| Code      | Language       | Proxy   | Code      | Language       | Proxy         |
|-----------|----------------|---------|-----------|----------------|---------------|
| `doi`     | Dogri          | Hindi   | `noe`     | Nimadi         | Hindi         |
| `raj`     | Rajasthani     | Hindi   | `kfy`     | Kumauni        | Hindi         |
| `bgc`     | Haryanvi       | Hindi   | `sgj`     | Surgujia       | Chhattisgarhi |
| `khr`     | Khortha        | Magahi  | `bgq`     | Bagri          | Hindi         |
| `mwr`     | Marwari        | Hindi   | `ahr`     | Ahirani        | Marathi       |
| `bns`     | Bundeli        | Hindi   | `bns_lmn` | Banjari        | Lambadi       |
| `mtr`     | Mewari         | Hindi   | `xnr`     | Kangri         | Pahari        |
| `wbr`     | Wagdi          | Hindi   | `mby`     | Mahasi Pahari  | Pahari        |
| `bhb`     | Bhili          | Hindi   | `kfr`     | Kachchhi       | Gujarati      |
| `hoj`     | Harauti        | Hindi   | `dcc`     | Dakini         | Urdu          |
| `bfy`     | Bagheli        | Hindi   | `brx`     | Bodo           | Assamese      |
| `spv`     | Sambalpuri     | Odia    | `grt`     | Garo           | Bengali       |
| `gbm`     | Garhwali       | Hindi   |           |                |               |
