# Relay: Capstone Proposal

## Choosing a model for a recurring workflow

**Team members:** Haoyang (Polly) Peng, Tianhui Zeng, Zhaojie Yan, Jingrui Zhang, and Zhengyuan Wu

# 1\. Vision and problem

Relay’s goal is to let employees ask for help in the tools they already use while their company chooses a model suited to the work. Before changing the model behind a recurring task, an engineering team needs to answer two questions. Which answers would get worse, and how much would it cost to get one right?

# 2\. User and buyer

Our first user is an engineer maintaining a financial-report Q\&A feature for analysts. Our buyer hypothesis is that the VP of Engineering who owns the model budget will approve a switch if the engineer can show the effect on accuracy, cost and response time. We will test that hypothesis by asking an engineer and a budget owner to use the prototype report to make a switch-or-keep decision and explain what evidence they still need.

# 3\. MVP and customer journey

The demo follows one workflow. An analyst gives an AI assistant a report excerpt and asks, “How much did revenue grow from last year?” Some questions take one calculation. Others require finding several figures and combining them. Relay will use examples of both to recommend a model for this workflow.

**Set up.** In a local Streamlit app, the engineer loads a file of report excerpts and questions. They set the acceptable quality loss before running the comparison.

**Inspect.** A reviewer independently checks disagreements and a random sample of matching answers against the report. After locking those judgments, the engineer can compare the named models side by side. The VP sees the proposed switch, correct answers per 100, cost per 1,000 correct answers and response time against the current model.

**Try it.** The engineer applies the recommendation to one new question in the app. The selected model answers directly. Relay saves the choice for that workflow and can rerun the benchmark when the model or workload changes. [RouteLLM](https://arxiv.org/abs/2406.18665) explores the related question of choosing a model for each incoming request.

# 4\. Data and scoring

We will use [FinQA](https://github.com/czyssrs/FinQA), a public dataset of expert-written questions about financial reports. We will draw 50 numeric questions from the published training set for development and 300 from the labeled public test set. The two samples will use different source reports. Both sets will include one-step and multi-step questions. We will publish the sampling seed and IDs. Models receive only the question, table and surrounding text. The annotated calculation and answer stay with the scorer.

A Python scorer will compare the returned value and unit with an independently reviewed answer after converting equivalent units. The published key is available for a separate post-lock check. Counts must match exactly. For rounded values, the reviewer records a tolerance based on the source precision. Wrong units, missing answers and malformed responses fail. Two teammates will independently score 30 development outputs with model names hidden, reconcile disagreements and freeze the scoring rules before the final run.

# 5\. Models and API budget

A Python runner sends the same prompt and excerpt to GPT-5.6 Luna, Terra and Sol through the OpenAI Responses API. Sol is the premium reference. We record model IDs, settings, usage, elapsed time and responses. At 2,000 uncached input and 200 total output tokens per call, 350 questions across three models would cost about $8.06 at the listed standard rates. The local budget is $20. The five-question classroom pilot provides an initial cost check. [Standard pricing](https://developers.openai.com/api/docs/pricing)

# 6\. Evaluation and switching rule

**What counts as viable?** Our proposed demo standard is at least 90% correct on the 300 held-out questions, with a loss of at most five percentage points versus Sol. We will compare models on the same questions and report results separately for one-step and multi-step work.

**How much does a correct answer cost?** Following [Cost-of-Pass](https://arxiv.org/abs/2504.13359), we divide all billed API spend, including failed attempts, by the number of correct answers. We will show median and 95th-percentile response times and list the one-time benchmark cost separately.

# 7\. Decision, risks and fallbacks

Relay will recommend the lowest model tier that clears the quality bar and costs less per correct answer than Sol. To qualify, the lower confidence bound on its accuracy difference from Sol must also be at least −5 percentage points. We will use paired resampling by source report and one-sided 97.5% bounds for the two planned comparisons. If neither cheaper tier qualifies, Relay will explain why. If even Sol misses the accuracy floor, the report will flag the workflow for review.

| Risk | Fallback |
| :---- | :---- |
| Public questions may be familiar to models. | Write 20 fresh variations with changed figures, verify the answers by hand and report this stress test separately. |
| A near tie leaves the switch uncertain. | Keep the current model when evidence is inconclusive. Show the interval and the cases where the models disagree. |
| A scoring shortcut hides errors. | Audit percentage and rounding cases during development. Log raw answers alongside scores so a reviewer can inspect each call. |
| API access or credits run out. | Save each completed call and resume from the last one. Demonstrate the saved run offline and label it as a replay. |

## Build plan and technical appendix

The team can divide the build across five deliverables covering the labeled dataset, the API runner and cost log, the scorer and human audit, the statistical comparison, and the Streamlit report. We will run ten questions end to end, freeze the prompt and scoring plan, then run the held-out set once.

The appendix will include the dataset split, prompt, model versions and rates, scorer rules, human agreement, per-question results and the command to reproduce the report. A completed benchmark and one fresh query are enough to demonstrate the decision from start to finish.
