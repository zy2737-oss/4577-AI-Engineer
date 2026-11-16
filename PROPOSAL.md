# Relay: Capstone Proposal

*A model router for everyday work*

**Team:** The Omnissiah’s Five

**Team members:** Haoyang (Polly) Peng, Tianhui Zeng, Zhaojie Yan, Jingrui Zhang, and Zhengyuan Wu

## 1. Vision and motivation

Relay is a single entry point for AI at work. An employee asks for help in plain language, and Relay chooses a model suited to the request. A routine email summary might go to a smaller model, while a code investigation might need a stronger one. Employees can focus on the work without having to keep up with which models are available or what each one does well.

## 2. Who it is for

Relay is designed for employees who use AI across their work, from writing and research to technical problem solving. Over time, it could sit behind tools employees already use and choose among models their organization has approved. The goal is to make model selection automatic while balancing output quality, cost, and response time.

## 3. MVP

One local Python script accepts a plain-language request in the terminal. It demonstrates two tasks: summarizing an email and analyzing a short code snippet. An explicit summary request goes to the cheaper model. Code analysis and unclear requests go to the stronger model. The script makes one model call and shows the selected model, its answer, and the estimated API cost.

**Demo scope:** Paste an email and a code question into the same prompt, one at a time. The demo uses a simple rule and one provider. It needs no web app or connection to company systems.

## 4. Data

We will write 24 fictional work requests, split evenly between email summaries and code questions, and define what a good answer must include for each. We will use eight requests to try the prompt and rule, then reserve 16 for evaluation. All emails and code examples will be created for the project.

## 5. Models and APIs

**One provider.** We plan to use Claude Haiku 5.5 for routine requests and Claude Sonnet 5.5 for the stronger tier. Each model receives the original request and returns a plain-text answer. Model selection runs in Python and does not require another model call.

**Prototype cost.** We will estimate cost from the API’s reported input and output tokens using the provider’s published prices. We will budget up to \$2 for the small benchmark and demo, with input and output limits and no automatic retries.

Source: [Anthropic API pricing](https://platform.claude.com/docs/en/about-claude/pricing)

## 6. Evaluation

Freeze the routing rule, then compare Relay, always Haiku, and always Sonnet on the same 16 held-out requests. Check each summary for the required facts and each code answer for the correct diagnosis and a workable fix. Record how many answers pass and the total API cost for each approach.

**Success target:** At least 14 of 16 answers pass, with no more than one additional failure versus always Sonnet and at least 20% lower API cost. If always Haiku clears the same quality bar at lower cost, use it for these tasks and report that routing added no value in this test.

## 7. Risks and fallbacks

**Task type may not predict difficulty.** Include easy code questions and tricky summaries so the experiment can show where the rule breaks.

**The examples cover a small slice of work.** Report results separately for each task and avoid drawing conclusions about tasks we did not test.

**The API may be unavailable during the demo.** Save a completed run with the original requests, model choices, outputs, and costs so we can show the results offline.
