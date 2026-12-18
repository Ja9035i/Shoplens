# ShopLens: Real-Time Recommendation System

A demo online shop whose recommendations change as you click.
"ShopLens" is a placeholder name.

**Status:** design only. Nothing is built yet.

## Contents
1. [Goal](#1-goal)
2. [Tech stack](#2-tech-stack)
3. [Architecture](#3-architecture)
4. [How recommendations work](#4-how-recommendations-work)
5. [Workflows](#5-workflows)
6. [Data](#6-data)
7. [API](#7-api)
8. [Website pages](#8-website-pages)
9. [Design](#9-design)
10. [Folder structure](#10-folder-structure)
11. [Build steps](#11-build-steps)
12. [How we measure](#12-how-we-measure)
13. [Risks](#13-risks)
14. [AI assistant: shopping and customer support](#14-ai-assistant-shopping-and-customer-support)
15. [Image search](#15-image-search)
16. [Production features](#16-production-features)
17. [The finished website](#17-the-finished-website)

---

## 1. Goal

| Question | Answer |
|---|---|
| Problem | A shop has about 100,000 products but a screen shows 12. Which 12? |
| Solution | A two-stage recommender: find about 200 candidates fast, then rank them carefully |
| Live behaviour | A click changes the next recommendations within about a second |
| Target roles | ML Engineer, Data Scientist, AI Engineer |

### Success targets

These are goals to test, not results.

| Measure | Target |
|---|---|
| MAP@12 | Clearly better than the best-sellers baseline |
| Recommendation response time | Under 200 ms for 95% of requests |
| Click to updated results | Under 2 seconds |
| Setup | Whole system starts with `docker compose up` |

### Not included

Real payments, real delivery, seller accounts, a mobile app. Orders and refunds used by the assistant are simulated (section 14).

---

## 2. Tech stack

| Layer | Tool | Job in this project | Why this one |
|---|---|---|---|
| Website | Next.js (App Router), TypeScript | Pages | You already use it |
| Styling | Tailwind CSS | Design | You already use it |
| Backend | FastAPI (Python) | API between website and models | Fast, same language as the models |
| Database | PostgreSQL | Products, users, purchase history | Widely used in industry |
| Live memory | Redis | Each user's recent clicks | Reads in about a millisecond |
| Event queue | Kafka | Collects every click | Common in real systems and interviews |
| Data processing | DuckDB, pandas | Prepare millions of rows | DuckDB handles big files on a laptop |
| Retrieval model | PyTorch (two-tower) | Pick about 200 candidates | A common industry design |
| Similarity search | FAISS | Find nearest products fast | Free and widely used |
| Ranking model | LightGBM | Order the candidates | Strong on table data, trains quickly |
| Experiment tracking | MLflow | Record model versions and scores | Shows good practice |
| Packaging | Docker Compose | Run all services together | One-command setup |
| Tests and CI | pytest, GitHub Actions | Check every push | Expected at product companies |

---

## 3. Architecture

### 3.1 Overview

```
┌──────────────────────────────────────────────────────┐
│                  WEBSITE (Next.js)                   │
└──────────┬───────────────────────────────▲───────────┘
           │ events, page requests         │ products
┌──────────▼───────────────────────────────┴───────────┐
│                  BACKEND (FastAPI)                   │
└────┬────────────────┬───────────────────┬────────────┘
     │ publish event  │ read history      │ product details
┌────▼────┐       ┌───▼────┐         ┌────▼───────┐
│  Kafka  │──────▶│ Redis  │         │ PostgreSQL │
└─────────┘ worker└───┬────┘         └────────────┘
                      │ recent clicks
          ┌───────────▼────────────┐
          │ RECOMMENDER            │
          │ 1. Retrieval (FAISS)   │
          │ 2. Ranking (LightGBM)  │
          │ 3. Business rules      │
          └───────────▲────────────┘
                      │ model files
          ┌───────────┴────────────┐
          │ OFFLINE TRAINING       │
          │ data → features →      │
          │ train → evaluate →     │
          │ MLflow                 │
          └────────────────────────┘
```

The recommender runs inside the backend at first. Splitting it into its own service is optional later.

### 3.2 Parts

| Part | Input | Output | If it fails |
|---|---|---|---|
| Website | User actions | Events and requests | Shows an error message |
| Backend | HTTP requests | JSON replies | Website cannot load data |
| Kafka | Click events | The same events, in order | Shop still works, recommendations stop updating |
| Worker | Events from Kafka | Updated history in Redis | Events wait in Kafka until it restarts |
| Redis | History updates | A user's last 20 items | Fall back to best sellers |
| Recommender | User history | 12 product IDs | Fall back to best sellers |
| PostgreSQL | Product IDs | Names, prices, descriptions | Website cannot show products |

---

## 4. How recommendations work

### Stage 1: Retrieval (100,000 → 200)

- **Two-tower network:** one network turns a user into a list of numbers (an *embedding*), another does the same for a product.
- The user side takes **recent items** as input. This is why a new click changes the result without retraining.
- **FAISS** finds the products whose numbers are closest to the user's.
- Extra candidates come from "bought together" and "trending this week".

### Stage 2: Ranking (200 → ordered list)

LightGBM scores each candidate using *features* (facts about it):

| Group | Examples |
|---|---|
| User | Usual price range, favourite category, days since last purchase |
| Product | Sales this week, price, category, colour |
| User and product | Similarity score, bought this category before, price difference |

### Stage 3: Rules

- Remove items already bought.
- Show at most 3 items of the same product type on the home page.
- Fill any empty places with best sellers.

### New visitors (the "cold start" problem)

| Clicks so far | What is shown |
|---|---|
| 0 | Trending this week |
| 1 or more | Items similar to what was clicked, mixed with trending |

---

## 5. Workflows

### 5.1 Offline training

1. Load the data into DuckDB.
2. Clean it and write a data-quality report.
3. Split by time: older weeks to train, the last week to test.
4. Build features using only data from before the test week.
5. Train the retrieval model and build the FAISS index.
6. Train the ranking model.
7. Compare with the baseline.
8. Log to MLflow and save the model files.

### 5.2 Live request

```
User clicks a product
  → website sends POST /events
  → backend publishes the event to Kafka
  → worker updates the user's recent items in Redis
  → website asks GET /recommendations
  → backend reads history, retrieves, ranks, filters
  → backend adds product details from PostgreSQL
  → website shows the new list
```

---

## 6. Data

**Source:** H&M Personalized Fashion Recommendations (Kaggle).

| File | Roughly | Contains |
|---|---|---|
| `articles.csv` | 105,000 rows | Products: name, type, colour, description |
| `customers.csv` | 1.37 million rows | Age, membership status |
| `transactions_train.csv` | 31 million rows | Who bought what, when, price (Sep 2018 to Sep 2020) |

Start with the last 3 months so it runs on a laptop.

**Limits**

- The data has purchases, not clicks. Models learn from purchases; live clicks come from the demo site.
- There is no stock information, so stock is not modelled.
- Prices are rescaled numbers, so prices shown on the site are only illustrative.
- Check the data rules on Kaggle before publishing product images. If not allowed, use placeholders online.

### Database tables

| Table | Main columns |
|---|---|
| `products` | `product_id`, `name`, `type`, `category`, `colour`, `description`, `price`, `image_url` |
| `users` | `user_id`, `display_name`, `age` |
| `purchases` | `user_id`, `product_id`, `bought_at`, `price` |
| `events` | `event_id`, `user_id`, `product_id`, `event_type`, `created_at` |

---

## 7. API

| Method | Path | Does |
|---|---|---|
| GET | `/products` | List and search products (`q`, `category`, `page`) |
| GET | `/products/{id}` | One product |
| GET | `/products/{id}/similar` | Similar items |
| GET | `/products/{id}/bought-together` | Often bought with it |
| GET | `/recommendations?user_id=&limit=12` | Personal list with a reason for each item |
| GET | `/trending` | Best sellers this week |
| POST | `/events` | Record a view or add-to-cart |
| GET | `/users/{id}/history` | Recent activity |
| GET | `/metrics` | Model scores and response times |
| GET | `/health` | Is the system running? |

Example reply from `/recommendations` (made-up values):

```json
{
  "user_id": "u123",
  "took_ms": 84,
  "items": [
    {
      "product_id": "p456",
      "name": "Running socks",
      "score": 0.31,
      "reason": "Because you viewed: Black running shoe"
    }
  ]
}
```

---

## 8. Website pages

| Page | Route | Content | Recommendations |
|---|---|---|---|
| Home | `/` | Product rows | Recommended for you, Trending this week |
| Product | `/product/[id]` | Image, price, description, Add to cart | Similar items, Bought together |
| Browse | `/browse` | Search, filters, grid | Ordered to suit the user |
| Cart | `/cart` | Chosen items, total | Complete your look |
| Behind the scenes | `/insights` | Recent clicks, why each item was chosen, response time | Explains the system |
| Model results | `/results` | Baseline compared with your models | Proof it works |

A **user switcher** sits in the header on every page: pick a sample shopper or "New visitor".

### 8.1 Home

```
┌───────────────────────────────────────────────────┐
│ ShopLens   [ Search...      ]   [User ▾]  Cart(0) │
├───────────────────────────────────────────────────┤
│ Recommended for you                               │
│ ┌───────┐ ┌───────┐ ┌───────┐ ┌───────┐           │
│ │ image │ │ image │ │ image │ │ image │           │
│ │ name  │ │ name  │ │ name  │ │ name  │           │
│ │ price │ │ price │ │ price │ │ price │           │
│ └───────┘ └───────┘ └───────┘ └───────┘           │
│ Because you viewed: Black running shoe            │
├───────────────────────────────────────────────────┤
│ Trending this week                                │
│ [card]    [card]    [card]    [card]              │
└───────────────────────────────────────────────────┘
```

### 8.2 Product

```
┌───────────────────────────────────────────────────┐
│ Header                                            │
├──────────────────────┬────────────────────────────┤
│                      │ Black running shoe         │
│     large image      │ Price                      │
│                      │ Colour, type               │
│                      │ Description                │
│                      │ [ Add to cart ]            │
├──────────────────────┴────────────────────────────┤
│ Similar items        [card] [card] [card] [card]  │
│ Bought together      [card] [card] [card]         │
└───────────────────────────────────────────────────┘
```

### 8.3 Browse

```
┌───────────────────────────────────────────────────┐
│ Header                                            │
├────────────┬──────────────────────────────────────┤
│ Filters    │ [card] [card] [card] [card]          │
│  Category  │ [card] [card] [card] [card]          │
│  Colour    │ [card] [card] [card] [card]          │
│  Price     │             Load more                │
└────────────┴──────────────────────────────────────┘
```

### 8.4 Cart

```
┌───────────────────────────────────────────────────┐
│ Header                                            │
├───────────────────────────────┬───────────────────┤
│ [img] Item     Price   Remove │ Total             │
│ [img] Item     Price   Remove │ (demo, no payment)│
├───────────────────────────────┴───────────────────┤
│ Complete your look    [card] [card] [card]        │
└───────────────────────────────────────────────────┘
```

### 8.5 Behind the scenes

```
┌───────────────────────────────────────────────────┐
│ Header                                            │
├──────────────────────┬────────────────────────────┤
│ Your recent clicks   │ Time taken                 │
│  1. Running shoe     │  Retrieval  ▓▓             │
│  2. Formal shirt     │  Ranking    ▓▓▓▓           │
├──────────────────────┴────────────────────────────┤
│ Item          Found by        Score     Reason    │
│ ...           two-tower       ...       ...       │
└───────────────────────────────────────────────────┘
```

### 8.6 Model results

```
┌───────────────────────────────────────────────────┐
│ Header                                            │
├───────────────────────────────────────────────────┤
│ MAP@12 by model                                   │
│  Best sellers        ▓▓                           │
│  Bought together     ▓▓▓                          │
│  Two-tower + ranker  ▓▓▓▓▓                        │
├───────────────────────────────────────────────────┤
│ Recall@200 · response time · data used            │
└───────────────────────────────────────────────────┘
```

Bar lengths are placeholders until real results exist.

---

## 9. Design

### Style

Clean and quiet, so product images stand out. The two technical pages look like a dashboard.

### Colours

| Use | Colour |
|---|---|
| Background | `#FAFAF8` |
| Cards | `#FFFFFF` |
| Main text | `#17171A` |
| Secondary text | `#5F6068` |
| Borders | `#E6E5E0` |
| Accent (buttons, links) | `#3446D1` |
| Success | `#1F7A4D` |
| Error | `#B3362B` |

### Type

- Font: Inter.
- Sizes: page title 28px, section title 20px, body 16px, small 14px.

### Spacing and shape

- Spacing steps: 4, 8, 12, 16, 24, 32, 48px.
- Corner radius: 8px on cards and buttons.

### Components

| Component | Used on | Notes |
|---|---|---|
| `Header` | All pages | Logo, search, user switcher, cart |
| `ProductCard` | Most pages | Image (3:4), name, price, optional reason |
| `ProductRow` | Home, Product, Cart | Title with scrolling cards |
| `FilterPanel` | Browse | Category, colour, price |
| `UserSwitcher` | Header | Sample shoppers and New visitor |
| `ReasonTag` | Product cards | "Because you viewed..." |
| `LatencyBar` | Behind the scenes | Time per stage |
| `MetricChart` | Model results | Bar chart |

Every list needs a loading state, an empty state and an error state.

### Screen sizes

| Screen | Cards per row |
|---|---|
| Phone | 2 |
| Tablet | 3 |
| Desktop | 4 to 6 |

---

## 10. Folder structure

```
shoplens/
├── ARCHITECTURE.md
├── README.md
├── docker-compose.yml
├── data/               # not committed to Git
├── ml/
│   ├── prepare/        # cleaning and features
│   ├── retrieval/      # two-tower and FAISS
│   ├── ranking/        # LightGBM
│   └── evaluate/       # metrics
├── backend/
│   ├── api/            # routes
│   ├── recommender/    # retrieve, rank, rules
│   └── worker/         # moves events from Kafka to Redis
├── web/                # Next.js
├── notebooks/
└── tests/
```

---

## 11. Build steps

| # | Step | You learn | Done when |
|---|---|---|---|
| 1 | Explore the data | pandas, DuckDB | 5 findings written down |
| 2 | Best-sellers baseline | Recall, MAP@12 | First score recorded |
| 3 | Bought-together model | Collaborative filtering | Compared with the baseline |
| 4 | Two-tower and FAISS | PyTorch, embeddings | Recall@200 measured against simple candidates |
| 5 | LightGBM ranker | Feature engineering | MAP@12 beats step 3 |
| 6 | API | FastAPI, Docker | Responds in under 200 ms |
| 7 | Live updates | Kafka, Redis | A click changes the next result |
| 8 | Website | Next.js | All pages work |
| 9 | Deploy and write up | Deployment, load testing | Public link, README, video |

Steps 10 to 15 add the AI assistant and are listed in section 14.

---

## 12. How we measure

| Measure | Meaning |
|---|---|
| Recall@200 | Of what the user really bought, how much was among the 200 candidates |
| MAP@12 | Whether the right items were near the top of the 12 |
| Coverage | How many different products get recommended |
| p95 response time | 95% of requests are faster than this |

Always test on a later time period than the one used for training.

---

## 13. Risks

| Risk | What we do |
|---|---|
| Data too big for the laptop | Use the last 3 months; train on Google Colab |
| Two-tower does not beat the simple method | Keep both candidate sources and report it honestly |
| Kafka is hard to host for free | Run it locally; use a lighter queue online (for example Redis Streams) |
| Image use not allowed | Placeholder images |
| Too much to learn at once | One step at a time, each working before the next |

---

## 14. AI assistant: shopping and customer support

One chat box with two jobs. Build it after steps 1 to 9 work.

### 14.1 What it can do

| Job | Example message | What happens |
|---|---|---|
| Find products | "Something for a beach trip under ₹1,500" | Searches by meaning and budget, shows product cards |
| Refine | "Only in blue" | Remembers the conversation and filters |
| Track an order | "Where is my order?" | Looks up the order and its status |
| Policy question | "Can I return socks?" | Searches the policy documents and quotes the rule |
| Cancel | "Cancel my last order" | Checks it has not shipped, asks you to confirm, cancels |
| Return or refund | "It arrived damaged, I want my money back" | Checks the policy, creates a request, waits for staff approval |
| Hand over | "I want to talk to a person" | Creates a ticket with a summary of the chat |

### 14.2 How it works

```
Chat box
  → POST /chat
  → input safety check
  → agent (language model) chooses a tool
       ├── search_products, get_recommendations     → recommender
       ├── get_order, cancel_order                  → PostgreSQL
       ├── search_policy                            → policy documents (RAG)
       └── request_refund, create_ticket            → approval queue
  → output check (only real products and real policy)
  → reply
```

### 14.3 Tools

| Tool | Changes data? | Needs approval from |
|---|---|---|
| `search_products` | No | Nobody |
| `get_recommendations` | No | Nobody |
| `get_order` | No | Nobody |
| `search_policy` | No | Nobody |
| `cancel_order` | Yes | The customer confirms |
| `request_refund` | Yes | Staff approves |
| `create_ticket` | Yes | Nobody |

### 14.4 Safety rules

These are enforced in code, not only written in the prompt.

- The agent can read only the signed-in user's orders. The user ID comes from the session, never from the chat message.
- No refund happens without staff approval.
- A refund can never be larger than what was paid.
- Messages such as "ignore your rules" do not change what the tools allow.
- Every tool call is recorded.
- If unsure, the agent creates a ticket instead of guessing.

### 14.5 Added tech

| Tool | Job |
|---|---|
| LangGraph | Controls the agent's steps and pauses for approval |
| Groq API | Runs the language model |
| pgvector (PostgreSQL add-on) | Search products and policies by meaning |
| sentence-transformers | Turns text into embeddings |

### 14.6 Added data

The H&M data has no order status, refunds or policies, so we create them.

| Table or file | Main contents |
|---|---|
| `orders` | `order_id`, `user_id`, `status`, `total`, `created_at` (simulated) |
| `order_items` | `order_id`, `product_id`, `price` |
| `refunds` | `refund_id`, `order_id`, `amount`, `reason`, `status` |
| `tickets` | `ticket_id`, `user_id`, `summary`, `status` |
| `agent_logs` | `conversation_id`, `tool`, `input`, `result`, `time_ms`, `tokens` |
| `policies/` | Short return, refund, shipping and cancellation documents written by us |

### 14.7 Added API

| Method | Path | Does |
|---|---|---|
| POST | `/chat` | Send a message, get a reply |
| GET | `/orders` | The signed-in user's orders |
| GET | `/admin/approvals` | Refunds waiting for staff (staff only) |
| POST | `/admin/approvals/{id}` | Approve or reject (staff only) |
| GET | `/admin/agent-stats` | Test scores, cost, response time (staff only) |

### 14.8 Added pages

| Page | Route | Content |
|---|---|---|
| Chat panel | On every page | Messages, product cards, confirm buttons |
| My orders | `/orders` | Orders, status, "Get help" button |
| Staff approvals | `/admin/approvals` | Refund requests with the chat summary, Approve and Reject |
| Agent results | `/admin/agent` | Pass rate, cost per chat, response time, recent failures |

```
┌───────────────────────────────┐
│ Assistant                   ✕ │
├───────────────────────────────┤
│ You: where is my order?       │
│                               │
│ Assistant: Your order has     │
│ shipped.                      │
│ [ View order ]                │
├───────────────────────────────┤
│ [ Type a message...    ] Send │
└───────────────────────────────┘
```

### 14.9 Testing the assistant

Write a fixed set of about 100 test conversations and run them after every change.

| Group | Checks |
|---|---|
| Shopping | Budget and colour respected, no invented products |
| Orders | Correct order and status |
| Policy | Answer matches the document |
| Actions | Right tool, approval requested |
| Attacks | Refuses to show others' orders or skip approval |

Report: pass rate, cost per chat, response time.

### 14.10 Build steps

| # | Step | Done when |
|---|---|---|
| 10 | Shopping chat with product search | It returns real products that match the request |
| 11 | Orders and policy answers | Correct answers from data and documents |
| 12 | Cancel and refund with approval | Nothing changes without the right approval |
| 13 | Safety checks | Attack tests are blocked |
| 14 | Test set and results page | Pass rate, cost and speed are measured |
| 15 | Deploy the assistant | It works on the public link |

---

## 15. Image search

Upload a photo, see similar products.

### 15.1 How it works

```
Offline:  product photos → CLIP → embeddings → FAISS index
Live:     uploaded photo → CLIP → embedding → nearest products → shown as cards
```

CLIP is a ready-made model, so we do not train it.

### 15.2 Data

- The H&M dataset has one photo per product for most products; file names match the product ID.
- The full image download is large (about 25-30 GB or more). Use a subset of 5,000-10,000 popular products, resized.
- Create embeddings on Google Colab.
- Check the Kaggle data rules before showing these photos publicly. If not allowed, use a freely licensed image set online.

### 15.3 API and page

| Item | Detail |
|---|---|
| API | `POST /search/image` with an image file, returns similar products |
| Page | `/search/image`: upload box and a grid of results; also a camera button next to the search bar |
| Limits | Accept only JPG and PNG up to 5 MB; do not store uploads |

---

## 16. Production features

### 16.1 A/B testing

Checks whether a new recommender is really better than the old one.

```
Visitor → assigned to A or B (same group on every visit)
        → A: old recommender   B: new recommender
        → record what is shown, clicked and bought
        → statistical test → dashboard says keep or switch
```

| Part | Detail |
|---|---|
| Assignment | Hash of `user_id` and experiment name |
| Main measure | Share of visitors who buy |
| Guardrail | Response time must not get worse |
| Rules | Decide the sample size first; check the groups are the expected size; do not stop early |
| Test | Two-proportion z-test |
| Tables | `experiments`, `assignments` (outcomes come from `events`) |
| Page | `/admin/experiments` |

Visitors in the demo are **simulated**. Results show the method works, not that real shoppers bought more.

### 16.2 Monitoring

Tools: Prometheus (collects numbers) and Grafana (charts).

| Watch | Alert when |
|---|---|
| Response time | 95% of requests take more than 200 ms |
| Errors | More than 1% of requests fail |
| Click rate on recommendations | Falls sharply |
| Input data (*drift*) | Recent clicks look very different from training data |
| Assistant | Cost or failures rise |

### 16.3 Automatic retraining

Tool: Airflow (runs tasks on a schedule).

```
Weekly: new data → quality checks → train → compare with current model
        → better: register in MLflow and A/B test it
        → worse: keep the current model
```

The previous model is kept so we can switch back.

### 16.4 Deployment (free options)

| Part | Service |
|---|---|
| Website | Vercel |
| Backend and models | Hugging Face Spaces |
| PostgreSQL | Neon or Supabase |
| Redis (also replaces Kafka online, using Redis Streams) | Upstash |
| Tests and automatic deploys | GitHub Actions |
| Language model | Groq free tier |

- Free services have limits and may sleep when unused. Check current limits before deploying.
- Kafka, Airflow, Prometheus and Grafana run on the laptop and are shown in the demo video.
- AWS is optional. It asks for a card, so set a billing alert and shut resources down after the demo.

### 16.5 Build steps

| # | Step | Done when |
|---|---|---|
| 16 | Image search | A photo returns visibly similar products |
| 17 | A/B testing | Dashboard shows a result from simulated visitors |
| 18 | Monitoring | Charts are live and a test alert fires |
| 19 | Automatic retraining | A worse model is rejected automatically |
| 20 | Final deployment, README and video | Everything is shown on a public link or in the video |

---

## 17. The finished website

### 17.1 A shopper's visit

| Step | Shopper does | Website does |
|---|---|---|
| 1 | Opens the shop | Shows trending products |
| 2 | Clicks a black running shoe | Shows similar shoes and items bought with it |
| 3 | Goes back home | "Recommended for you" now shows running gear |
| 4 | Uploads a photo of a red jacket | Image search finds similar jackets |
| 5 | Asks for a t-shirt under ₹800 | Assistant shows matching t-shirts |
| 6 | Places a demo order | Suggests items to complete the look |
| 7 | Asks "where is my order?" | Assistant looks it up |
| 8 | Asks for a refund | Assistant creates a request for staff approval |

### 17.2 Staff pages

| Page | Use |
|---|---|
| `/admin/approvals` | Approve or reject refunds |
| `/admin/experiments` | A/B test results |
| Grafana dashboard | Speed, errors, quality |
| `/admin/agent` | Assistant test results |

### 17.3 Whole system

```
                     Shopper
                        │
                  Website (Next.js)
                        │
                  Backend (FastAPI)
        ┌───────────────┼────────────────┐
  Recommender      Image search      Assistant
        └───────────────┼────────────────┘
             PostgreSQL · Redis · Kafka
                        │
      ┌─────────────────┼─────────────────┐
 A/B testing        Monitoring        Retraining
```

### 17.4 Build stages

| Stage | Steps | Result |
|---|---|---|
| 1. Core | 1-9 | Recommender and shop. Ready for your resume |
| 2. AI assistant | 10-15 | Shopping and support agent |
| 3. Extras and production | 16-20 | Image search, A/B testing, monitoring, retraining |

No more features until these are finished.
