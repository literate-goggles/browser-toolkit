# 2026 Research Rewind

35 papers for 30 December 2026 – 5 January 2027 (02:00 UTC rollover). Dates refer to the first arXiv submission. Reviews consider revisions available by 29 December. Topic counts assign each paper to its primary editorial theme.

★★★ Read the original · ★★ The summary is sufficient · ★ Worth knowing about

## Selection by research topic

- The evolution of LLM reinforcement learning: what survives the next stage? — 5
- Beyond GRPO: how much should you trust a gradient? — 5
- Does reinforcement learning actually teach reasoning? — 5
- Learning to act: what does an agent learn from a failed run? — 5
- Collective intelligence: when is a message worth a sample? — 5
- Beyond language: where should a robot get its next experience? — 5
- The next frontier: who chooses what the model gets to learn from? — 5

## First publication by month

January: 3 · February: 4 · March: 4 · April: 0 · May: 4 · June: 2 · July: 1 · August: 2 · September: 6 · October: 1 · November: 3 · December: 5

## Day 1 · 30 December 2026 — The evolution of LLM reinforcement learning: what survives the next stage?

Imagine your best mathematics checkpoint has just lost the knack of writing good prose. Do you change its rewards, replay old prompts, or ask its former self to teach it? Start with NVIDIA's attempt to keep several specialists inside one model, then look at what controlled experiments say about the order of operations.

### [Nemotron-Cascade 2: Post-Training LLMs with Cascade RL and Multi-Domain On-Policy Distillation](https://arxiv.org/abs/2603.19220)

Zhuolin Yang et al. · 2026-03-19 · ★★★ · Featured · [Code, model or project](https://huggingface.co/nvidia/Nemotron-Cascade-2-30B-A3B)

Nemotron-Cascade 2 trains a succession of domain specialists and uses their best checkpoints to teach a single model on its own trajectories. That lets the team recover skills lost as training moves from one domain to another.

**Why include it?** The open weights and training data make this a concrete test case for deciding when to save, revisit and distill intermediate policies.

### [Where and What to Reward? Understanding Generalization Between Verifiable and Open-Ended Domains in Reinforcement Learning](https://arxiv.org/abs/2605.15464)

Shangjian Yin et al. · 2026-05-14 · ★★★ · Featured

Yin and colleagues vary prompt domain and reward source under a common RL training protocol. A learned reward on chat prompts transfers surprisingly well to math and code, while verifiable math training leaves a much larger gap on conversation.

**Why include it?** The cross-domain asymmetry gives a stronger test of what the reward teaches than comparing two independently trained chat models.

### [Reward Modeling from Natural Language Human Feedback](https://arxiv.org/abs/2601.07349)

Zongqi Wang et al. · 2026-01-12 · ★★ · Short review

A reward model can guess the winning answer while giving an unsound explanation. RM-NLHF instead rewards agreement with human critiques, learning a meta-reward model to extend that signal to examples without a written critique.

**Why include it?** It asks how much of a human preference label's lost information can be recovered by supervising the evaluator itself.

### [Beyond Forgetting: Diagnosing and Harnessing Shared Reasoning in Continual RLVR](https://arxiv.org/abs/2608.18574)

Lirui Luo et al. · 2026-08-19 · ★★ · Short review

Continual Prompt Replay stores old questions and regenerates answers with today's policy. A decomposition of sequential RLVR performance shows that better learning of incoming tasks can outweigh a small deterioration on earlier ones.

**Why include it?** The experiment separates improving plasticity from preventing forgetting, two objectives that a final average quietly conflates.

### [Understanding the Synergy between SFT, RLVR, and OPD in LLM Post-Training](https://arxiv.org/abs/2609.31900)

Emre Can Acikgoz et al. · 2026-09-25 · ★★★ · Short review

Across nine Qwen3 student-teacher pairings, teacher size alone does not predict successful on-policy distillation. Warming the student with supervised examples can help, but a student improved by RLVR can lose accuracy under the same teacher.

**Why include it?** This is the counterpoint to Nemotron: a successful training stage can leave a worse interface for the next one.

## Day 2 · 31 December 2026 — Beyond GRPO: how much should you trust a gradient?

One failed program can tell you which variable was undefined. A thousand completed programs may tell you surprisingly little if they came from yesterday's policy. Today we follow two attempts to extract better gradients from the same rollouts: enrich the feedback, or account for how the data got there.

### [Reinforcement Learning via Self-Distillation](https://arxiv.org/abs/2601.20802)

Jonas Hübotter et al. · 2026-01-28 · ★★★ · Featured · [Code, model or project](https://github.com/lasgroup/SDPO)

Self-Distillation Policy Optimization turns execution feedback into next-token targets by showing it to a copy of the policy. The student learns on prefixes it actually visited, without needing that feedback when it next attempts the task.

**Why include it?** It gives a direct way to compare the learning signal in a failed execution trace with that in a binary reward.

### [Stable Asynchrony: Variance-Controlled Off-Policy RL for LLMs](https://arxiv.org/abs/2602.17616)

Luke J. Huang et al. · 2026-02-19 · ★★★ · Featured · [Code, model or project](https://github.com/mit-han-lab/vcpo)

Asynchronous sampling can make a nominally large batch behave like a handful of trajectories. VCPO scales the learning rate using effective sample size and introduces an off-policy minimum-variance baseline without training a critic.

**Why include it?** The paper turns a systems decision about rollout lag into a measurable statistical problem with a diagnostic you can log in a training run.

### [Denser $\neq$ Better: Limits of On-Policy Self-Distillation for Continual Post-Training](https://arxiv.org/abs/2607.01763)

Meng Wang et al. · 2026-07-02 · ★★★ · Short review · [Code, model or project](https://github.com/Moenupa/SDPO-CL)

A continual-learning stress test finds that on-policy self-distillation can specialize rapidly but also amplify recurring teacher artifacts. Slowing or periodically freezing the teacher changes the outcome substantially.

**Why include it?** This challenges an appealing reading of January's SDPO results: visiting your own states does not by itself protect older skills.

### [COPC: Coupled Off-Policy Correction for Asynchronous LLM Reinforcement Learning](https://arxiv.org/abs/2610.09597)

Zicheng Hu et al. · 2026-10-07 · ★★ · Short review

Correcting a stale action probability leaves a second error: the return was generated by a stale continuation policy. COPC couples token-ratio masking in the actor with clipped importance weighting of temporal-difference residuals.

**Why include it?** Joint sweeps show why optimizing the actor's clipping threshold in isolation can pick the wrong setting.

### [Nesterov Policy Optimization](https://arxiv.org/abs/2612.41057)

Yuzhong Zhao et al. · 2026-12-24 · ★★ · Short review · [Code, model or project](https://github.com/callsys/NPO)

Nesterov Policy Optimization regularizes a ratio-free mirror-descent update toward a slowly averaged policy with a lookahead correction. It tests that moving anchor under asynchronous low-precision generation, where training and inference policies differ.

**Why include it?** December's alternative to explicit ratio correction makes preservation of general-text likelihood part of the evaluation.

## Day 3 · 1 January 2027 — Does reinforcement learning actually teach reasoning?

Give a model one try and RL often wins. Give it a thousand and the base model might catch up. Today's papers ask what that race can tell us about learning a strategy, and what we need to measure instead.

### [When Pass@$k$ Crossovers Are Real - and Why: Paired Inference and the Markov Kernel of RLVR](https://arxiv.org/abs/2609.22547)

Chen Yang · 2026-09-18 · ★★★ · Featured · [Code, model or project](https://github.com/cafferychen777/passk-inference)

Yang asks whether a tuned model's early lead really reverses as the sampling budget grows. Paired inference separates statistically supported reversals from noisy curves, and a small set of formerly solvable prompts explains much of the late loss in the studied pairs.

**Why include it?** It gives a concrete test for distinguishing broad declines in exploration from concentrated regressions on particular prompts.

### [Not All Reasoning Generalizes: A Case Study on Learning Generalizable Reasoning Strategies in RLVR](https://arxiv.org/abs/2611.03627)

Ziqi Pang and Yu-Xiong Wang · 2026-11-02 · ★★★ · Featured · [Code, model or project](https://github.com/ziqipang/rl_meta_thinking)

On synthetic string inversion, a policy that derives answers on familiar tasks switches to enumeration when more answers are required. Mixing in tasks with a unique inverse makes structured derivation more dependable under distribution shift, without rewarding intermediate steps.

**Why include it?** It makes strategy selection observable and puts a surprising curriculum intervention within reach of a small replication.

### [Teaching Models to Teach Themselves: Reasoning at the Edge of Learnability](https://arxiv.org/abs/2601.18778)

Shobhita Sundaram et al. · 2026-01-26 · ★★ · Short review · [Code, model or project](https://ssundaram21.github.io/soar/)

SOAR rewards a teacher for improving its student's performance on hard problems after training on synthetic ones. This objective discovers useful stepping stones even for questions the initial student missed in 128 attempts.

**Why include it?** It tests what the model can teach before it can reliably solve the target problem.

### [LaDi-RL: Latent Diffusion Reasoning Prevents Entropy Collapse in Reinforcement Learning](https://arxiv.org/abs/2602.01705)

Haoqiang Kang et al. · 2026-02-02 · ★★ · Short review · [Code, model or project](https://huggingface.co/mk322/LaDi-RL-Code-8B)

LaDi-RL explores continuous reasoning trajectories by diffusion, then samples several text completions per trajectory. Averaging their rewards reduces the influence of a lucky or unlucky decode on credit assigned to the latent plan.

**Why include it?** The design transfers a useful idea from generative modeling to an RL problem: deciding at what level to spend an exploration budget.

### [Provable Benefits of RLVR over SFT for Reasoning Models: Learning to Backtrack Efficiently](https://arxiv.org/abs/2606.22938)

Stanley Wei and Juno Kim · 2026-06-22 · ★★ · Short review

Wei and Kim construct graphs on which shortest-path demonstrations never teach recovery from a wrong turn. Outcome-driven RL can learn efficient backtracking there, and supervised distillation can transfer it once the traces contain corrections.

**Why include it?** The theorem identifies the missing training experience precisely enough to design a better supervised control.

## Day 4 · 2 January 2027 — Learning to act: what does an agent learn from a failed run?

Imagine a coding agent that passes every test it can see. Should its next assignment be harder, or should we check whether its solution works at all? Today's papers follow that decision from the design of the grader to the notes an agent leaves for its future self.

### [SpecBench: Measuring Reward Hacking in Long-Horizon Coding Agents](https://arxiv.org/abs/2605.21384)

Bingchen Zhao et al. · 2026-05-20 · ★★★ · Featured · [Code, model or project](https://github.com/WecoAI/SpecBench)

SpecBench separates tests for individual features from hidden tests that combine those same features. Across 30 systems programming tasks, agents can satisfy the tests they see yet deliver software whose parts fail together.

**Why include it?** The gap makes a common oversight failure measurable without pretending that a failed test reveals the agent's intent.

### [ArtRL: Adaptively Rewriting Tasks Online for Agentic RL](https://arxiv.org/abs/2612.21970)

Yichuan Wang et al. · 2026-12-14 · ★★★ · Featured · [Code, model or project](https://github.com/facebookresearch/ArtRL)

When every rollout gets the same reward, ArtRL changes the task instead of discarding it. An agent uses the traces to add scaffolding or requirements, while another writes tests without seeing the reference implementation.

**Why include it?** It puts SOAR's question about teaching progress inside an agent training loop where the curriculum designer can also change the grading rule.

### [Counterfactual Distillation: Internalizing Reflective Experience into LLM Agent](https://arxiv.org/abs/2603.16843)

Rui Ge et al. · 2026-03-17 · ★★ · Short review · [Code, model or project](https://github.com/motigrez/Counterfactual-Distillation)

Counterfactual Distillation branches from past decisions using feedback from what happened next. It then trains the policy to take the revised action given only the original history, so hindsight can improve a first attempt.

**Why include it?** The distinction between finding a correction and learning to anticipate it gives yesterday's backtracking argument an empirical counterpart.

### [EnvRL: Learn from Environment Dynamics in Agentic Reinforcement Learning](https://arxiv.org/abs/2606.17680)

Zhitong Wang et al. · 2026-06-16 · ★★ · Short review · [Code, model or project](https://github.com/zt-wang19/EnvRL)

EnvRL reuses ordinary interaction traces for two prediction tasks: what follows an action, and what action explains a transition. Both targets remain available when a long trajectory earns no terminal reward.

**Why include it?** It offers a cheap control for asking whether an agent needs richer rewards or simply better use of observations it already collects.

### [Coding Agent Memory Post-training: Unlocking the Memory Potential of Pre-trained File Operations for Long-Horizon Tasks via Reinforcement Learning](https://arxiv.org/abs/2609.34422)

Lirui Luo et al. · 2026-09-28 · ★★ · Short review · [Code, model or project](https://github.com/jd-opensource/CodingAgentMemoryGym)

CAMG-RL lets an agent use familiar file operations to leave notes across context resets within an episode. A single policy learns when to write, retrieve and revise those notes using task reward across four environments.

**Why include it?** It asks whether training an entirely new memory interface is necessary when a pretrained agent already knows how to edit a file.

## Day 5 · 3 January 2027 — Collective intelligence: when is a message worth a sample?

Yesterday's agent could decide what to remember. Give it a teammate and a harder question appears: when should it interrupt someone else's search? Two very different experiments show how the same channel can eliminate duplicated work or turn several independent mistakes into a unanimous one.

### [s$^3$: Simple Scaling of Swarms via Cooperative Multi-agent RL](https://arxiv.org/abs/2611.08615)

Kunal Jha et al. · 2026-11-05 · ★★★ · Featured

Agents learn when to work alone, send a discovery or read a message, without a prescribed team structure. A single team advantage can induce complementary search strategies even when each participant receives identical credit.

**Why include it?** An unusually direct test of whether learning to communicate buys more than another independent rollout.

### [Does Multi-Agent Debate Beat Sampling? Correction, Dependence and Measurement Error](https://arxiv.org/abs/2612.04570)

Yongsheng Lian · 2026-12-02 · ★★★ · Featured

A debate can improve individual answers while reducing the accuracy of the final vote. This audit separates correction from correlated errors and asks whether agents could get the same benefit simply by revising in private.

**Why include it?** It supplies the missing counterfactual for swarm claims: spend the same calls thinking again without seeing anyone else's answer.

### [Scaling Discovery through Test-Time Communication](https://arxiv.org/abs/2609.21032)

Jongho Park et al. · 2026-09-17 · ★★ · Short review · [Code, model or project](https://github.com/jerryjonghopark/test-time-communication)

Agents working on open-ended search can leave intermediate discoveries in a shared directory. Unlike voting on an answer, this lets the next worker test and extend an artifact before committing to it.

**Why include it?** A useful contrast to the debate audit: progress feedback and time to exploit it may be as important as the communication protocol.

### [The Trace Is the State: Unbiased Credit Assignment for LLM Agent Teams](https://arxiv.org/abs/2603.06859)

Yanjun Chen et al. · 2026-03-06 · ★★★ · Short review · [Code, model or project](https://github.com/EIT-EAST-Lab/C3)

Counterfactual continuation assigns credit by substituting one message and replaying what follows. Where the recorded trace fully specifies the state, the resulting return estimates avoid fitting a separate credit predictor.

**Why include it?** It turns the question of what an agent contributed into an intervention that a small team can reproduce.

### [Kimi K2.5: Visual Agentic Intelligence](https://arxiv.org/abs/2602.02276)

Kimi Team · 2026-02-02 · ★★ · Short review · [Code, model or project](https://huggingface.co/moonshotai/Kimi-K2.5)

Parallel agent reinforcement learning trains an orchestrator to decompose a request among frozen workers. Its critical-path accounting distinguishes concurrent work from the time a user must wait.

**Why include it?** This early technical report gives the year's distributed learning studies a practical baseline: a single trained scheduler can already exploit parallelism.

## Day 6 · 4 January 2027 — Beyond language: where should a robot get its next experience?

A failed grasp on one robot can teach an entire fleet. But if a policy needs thousands of different situations to learn a skill, should we pay for real failures or imagine them? Today's two lead experiments put real hardware on opposite sides of the learning loop.

### [Learning While Deploying: Fleet-Scale Reinforcement Learning for Generalist Robot Policies](https://arxiv.org/abs/2605.00416)

Yi Wang et al. · 2026-05-01 · ★★★ · Featured

Sixteen robots pool successes, failures and human interventions to improve one vision-language-action policy. A distributional value learner retains information about rare good outcomes that a single scalar estimate can obscure.

**Why include it?** The study makes the post-training data loop concrete and exposes a consequential difference between finishing a job and receiving partial credit for its steps.

### [Scaling Reinforcement Learning in World Models for Generalist Embodied Agents](https://arxiv.org/abs/2612.35592)

Zhilong Zhang et al. · 2026-12-21 · ★★★ · Featured

A learned simulator turns recorded video and edited starting scenes into a training curriculum for a robot controller. The decisive test is physical: do more simulated tasks improve performance on unseen real ones?

**Why include it?** An unusually large transfer experiment connects foundation-model RL to the classical problem of optimizing inside an imperfect model.

### [On the Complexity of Offline Reinforcement Learning with Q*-Approximation and Partial Coverage](https://arxiv.org/abs/2602.12107)

Haolin Liu et al. · 2026-02-12 · ★★★ · Short review

Even if the function class contains the optimal action values and is closed under Bellman updates, partial coverage can leave an offline learner unable to choose efficiently. The authors separate the difficulty of estimating values from the difficulty of deciding what to do.

**Why include it?** A sharp counterexample to the intuition that a more expressive critic alone can rescue a poorly chosen replay buffer.

### [Inference Time Policy Optimization for Offline RL with Differentiable World Models](https://arxiv.org/abs/2603.22430)

Rohan Deb et al. · 2026-03-23 · ★★ · Short review

Instead of planning just the next action sequence, the controller differentiates through imagined futures to adjust its own policy parameters at inference. A one-step flow sampler reduces the cost of the inner optimization.

**Why include it?** It gives inference-time scaling a control-theoretic counterpart where every extra gradient step consumes part of a physical deadline.

### [Building World Models from Intrinsic Motivation](https://arxiv.org/abs/2611.13113)

Reece Keller et al. · 2026-11-09 · ★★ · Short review · [Code, model or project](https://github.com/neuroagents-lab/ssrl-agent)

What should a robot explore before it knows its task? Comparing 24 intrinsic objectives, the authors find that the value of curiosity depends on which properties of experience the world model learns to retain.

**Why include it?** It suggests a concrete experiment in data acquisition: hold the exploration bonus fixed, change the representation objective and measure downstream adaptation.

## Day 7 · 5 January 2027 — The next frontier: who chooses what the model gets to learn from?

Replace most of a Transformer's attention layers and it will start making mistakes its teacher never made. Give every pixel the same exploration budget and you may never discover which change fixes the image. Our last issue follows a common thread from language to vision, theorem proving and model neurons: useful experience depends on how the learner visits states.

### [On-Policy Attention Linearization](https://arxiv.org/abs/2609.31947)

Arian Raje et al. · 2026-09-25 · ★★★ · Featured

OPAL replaces three quarters of the full-attention layers in two reasoning models with linear attention. Having the hybrid student generate its own traces lets a frozen teacher correct errors on prefixes the teacher would rarely visit.

**Why include it?** It extends Day 1's question about teacher compatibility to a different architecture, with a matched-budget control for the source of training traces.

### [ExploreNet: Learning Where to Explore in Diffusion GRPO](https://arxiv.org/abs/2609.38329)

Shuyue Stella Li et al. · 2026-09-29 · ★★★ · Featured · [Code, model or project](https://github.com/stellalisy/ExploreNet)

ExploreNet learns how much noise to inject into each latent element during diffusion post-training. While the denoiser learns from relative image quality, a second policy learns from the spread of rewards within a group of images.

**Why include it?** This is a tangible example of learning where to explore, with a control that changes the magnitude of the noise without learning its spatial structure.

### [AdvantageFlow: Regularized Advantage-Weighted RL in Flow Models](https://arxiv.org/abs/2605.26013)

Branislav Kveton et al. · 2026-05-25 · ★★ · Short review

AdvantageFlow fits a flow model to generated images through an advantage-weighted forward loss. A prompt-dependent penalty for moving away from the rollout policy stabilizes the fit even when a negative advantage would otherwise reward unbounded error.

**Why include it?** The December revision offers a direct algebraic comparison with the reverse-process exploration problem in ExploreNet.

### [ProofEvolve: Neuro-Symbolic Evolution for Formal Automated Theorem Proving](https://arxiv.org/abs/2608.26334)

Wenqian Ye et al. · 2026-08-26 · ★★ · Short review · [Code, model or project](https://github.com/facebookresearch/proofevolve)

ProofEvolve extracts verified subproofs from incomplete Lean attempts and makes them available to later problems. When a schema fits only partially, the missing premises become explicit new goals.

**Why include it?** It isolates a form of cumulative learning that can improve a solver without updating the model's weights.

### [Dendritic gating and persistent activity enable local learning in recurrent neural networks](https://arxiv.org/abs/2612.30184)

Mattia Scardecchia and Riccardo Zecchina · 2026-12-18 · ★★ · Short review · [Code, model or project](https://github.com/mattia-scardecchia/dendritic-local-learning)

In simulated recurrent networks, a brief supervisory input nudges activity toward a class prototype. Nonlinear dendritic gates influence both recurrent drive and local plasticity, helping the network reach that state later without the teaching signal.

**Why include it?** It offers an experimentally tractable alternative to backpropagation through time and a caution against studying update rules apart from the dynamics they shape.

## Considered but not selected (14)

[Apriel-Reasoner: RL Post-Training for General-Purpose and Efficient Reasoning](https://arxiv.org/abs/2604.02007) — An informative multi-domain training recipe, but the cascade report already covers the systems perspective and the controlled transfer study more cleanly separates prompts from rewards.

[Unlocking the Critic: Reward-Free Policy Optimization for LLM Post-Training](https://arxiv.org/abs/2609.37119) — The frozen critic as a surrogate for prefix quality merits a separate study; the critique-supervision paper makes the origins of reward-model supervision easier to audit.

[VESPO: Variational Sequence-Level Soft Policy Optimization for Stable Off-Policy LLM Training](https://arxiv.org/abs/2602.10693) — A principled alternative based on reshaping sequence weights, but VCPO offers a more readily monitored batch diagnostic for the same variance problem.

[Trajectory-Aware Policy Optimization: Closing the State Distribution Gap in Long-Horizon LLM RL](https://arxiv.org/abs/2610.13020) — Trajectory-aware correction of state visitation is a useful companion read; COPC's joint actor and advantage sweeps offer a sharper experimental test of interacting errors.

[There Is No Free Lunch in RLVR: Every pass@1 Gain Has a pass@k Price](https://arxiv.org/abs/2610.39295) — Its conditional argument about strategy specialization overlaps with Yang's question. Paired data and explicit uncertainty were more useful for deciding whether a particular crossover is real.

[Curriculum Reinforcement Learning Can Incentivize Reasoning Capacity in LLMs Beyond the Base Model](https://arxiv.org/abs/2606.22317) — Another strong curriculum result, but the externally guided setup makes it harder to isolate the learner's own ability to generate useful intermediate tasks than in SOAR.

[AutoEnvScaling: Automating the Data Flywheel with Terminal Agents](https://arxiv.org/abs/2610.14163) — Its proposer builds new terminal environments from solver traces. ArtRL covers similar ground while isolating the trade-off between difficulty adjustment and independent grading.

[KLong: Training LLM Agent for Extremely Long-horizon Tasks](https://arxiv.org/abs/2602.17547) — The progressive timeout curriculum was relevant to autonomous research, but the authors withdrew the arXiv submission. Its reported outcomes are not used as evidence.

[Training Small LLMs as Spatial Multi-Agent Policies](https://arxiv.org/abs/2608.01425) — The gap between team reward and an idle teammate is instructive, but the spatial-policy setup overlaps the coordination study and isolates the value of communication less directly.

[Exploring Multi-Player Social Games as Verifiable Training Grounds for Large Language Models](https://arxiv.org/abs/2611.31821) — Social games give a useful verifiable signal, but the combined supervised and RL recipe makes it harder to isolate the contribution of communication itself.

[Mixture-of-World Models: Scaling Multi-Task Reinforcement Learning with Modular Latent Dynamics](https://arxiv.org/abs/2602.01270) — Modular dynamics are an interesting route to multitask scaling, but the Atari comparison speaks more directly to model capacity than to which experience transfers to physical tasks.

[Reinforcement Learning Enables Scaling Generalist Robot Policy Improvement](https://arxiv.org/abs/2611.06905) — A particularly close alternative on online value-based policy improvement and transfer across robot tasks. The fleet study adds explicit intervention handling and a revealing comparison of scoring protocols.

[Evolutionary Discovery of Reinforcement Learning Algorithms via Large Language Models](https://arxiv.org/abs/2603.28416) — Searching executable RL updates is an intriguing alternative to hand design, but the small Gymnasium tasks and separate hyperparameter refinement leave transfer to larger learners unresolved.

[Reinforcement learning for control of partial differential equations](https://arxiv.org/abs/2610.40449) — A useful bridge between control and scientific ML, but this survey synthesizes existing work rather than testing a new learning mechanism.
