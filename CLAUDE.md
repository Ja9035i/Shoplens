# ShopLens: instructions for Claude

## Project
A demo online shop with real-time recommendations, an AI shopping and support assistant,
image search, A/B testing, monitoring and retraining.

- Design: `ARCHITECTURE.md`
- Plan: `tasks/plan.md`
- Checklist: `tasks/todo.md` (ticks here are the source of truth)

Where the build order differs, `tasks/plan.md` wins over `ARCHITECTURE.md`.

## Git rules
- **Do not run any Git or GitHub operation**: no `git init`, `add`, `commit`, `push`, branch or merge,
  no pull requests, no repository creation, and no `git` or `gh` commands of any kind.
- After a task, list the changed files. The user handles Git.
- This applies to every task, including ones whose plan mentions CI or deployment.
  If a step needs code on GitHub, explain it and let the user do it.

## How to work
The user is learning. Learning matters more than speed.

1. Do one task from the plan at a time.
2. **Before building:** say what will be built and why.
3. **Build** it, then run the task's checks and show the real output.
4. **Teach** every tool and skill used in that task, tool by tool:
   - start from basics, with a tiny example
   - explain what it is, how it works inside, and what the important lines of code do
   - define each new term the first time
   - give interview questions with simple answers
5. **Your turn:** give the user one small change or question to do.
6. Wait for the user before starting the next task.

Use plain, short English and small tables or diagrams.

## GPU (RTX 5050 laptop)
- Before running any step that uses the GPU (model training, building embeddings), **stop and ask
  the user to turn on performance mode and plug in the charger.** Wait for their reply.
- Say roughly which step needs it and why. Do not ask for steps that only use the CPU.
- After the GPU step finishes, tell the user they can switch back.

## Project rules
- Secrets only in `.env`. Never print them.
- Do not put files from `data/` or trained models in Git.
- Keep data, models and Docker storage on D:. C: has little free space.
- Report only measured results. Label simulated data and made-up examples.
- Do not publish anything (deploy, public link, data or images) without asking first.
- Check the Kaggle H&M data rules before showing data or images publicly.
