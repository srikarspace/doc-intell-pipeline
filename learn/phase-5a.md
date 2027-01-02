# Phase 5a: a local engine and a local model

In this part, you learn what runs a model on your own GPU, and where its files live. You check what is already on
the PC, do the memory math on paper, start the server, and send it one real contract. Each step has a checkpoint.

This is part 1 of 2 for Phase 5a. Part 5a2 measures the options and you choose them.

## Words used in this part

Read these first.

- **Engine**: the program that runs a model. Example: `llama-server` from llama.cpp.
- **Weights**: the numbers inside the model, learned in training. Qwen3.8-27B has about 27 billion of them.
- **GGUF**: one file format for weights. One `.gguf` file holds the whole model. Like a `.zip` made for engines.
- **Quantization**: storing each weight with fewer bits. 16 bits per weight becomes about 4 or 5. The file gets
  smaller, and the answers get a little worse.
- **Bits per weight (BPW)**: the average number of bits for one weight. Example: our file is 5.17 BPW.
- **VRAM**: the memory on the GPU. The RTX 3090 has 24 GiB.
- **GB and GiB**: GB is 1,000,000,000 bytes. GiB is 1,073,741,824 bytes. Hugging Face shows GB, and llama.cpp
  shows GiB and MiB. Example: 17.66 GB is 16.44 GiB.
- **Token**: a piece of a word. Example: "contract" may be one token, "Kubient" may be three.
- **Context**: the most tokens one call can hold: the prompt plus the answer, thinking included.
- **KV cache**: memory where the model keeps what it has read so far in a call. It grows with the context.
- **f16 and q8_0**: two ways to store the KV cache, with 16 or about 8 bits per number. Step 3 explains them.
- **Slot**: one place for a call on the server. One slot means one call at a time.
- **Prompt speed and output speed**: tokens per second (tok/s) for reading the prompt, and for writing the answer.
  Reading is fast. Writing is slow, because it makes one token at a time.
- **Thinking**: hidden text the model writes before the answer. It costs output tokens, so it costs time.
- **OpenAI-style API**: the same routes and JSON as OpenAI. Example: `POST /v1/chat/completions`. Our client
  already speaks it, because OpenRouter uses it too.

## Objectives

By the end of this part you should be able to:

1. Say what the engine is, what the model file is, and why both live outside this project.
2. Read a quant name like `UD-Q4_K_XL`, and guess its size and quality.
3. Work out the GPU memory a model needs for a given context, on paper, and check it against the server log.
4. Start `llama-server`, call it with `curl`, and send a real contract with our JSON schema.
5. Compare `llama-server` with Ollama, vLLM and SGLang, and say why we picked it.

## Dependencies

Nothing new to install. Both pieces are already on the PC, in one machine folder that every project shares:

- **`LLM_HOME`**: an environment variable that points at that folder, `~/llm`. It is set in `~/.bashrc`:
  `export LLM_HOME="$HOME/llm"`. Like `NODE_PATH` or `JAVA_HOME`.
- **Engine**: llama.cpp `b13719`, built from source with CUDA, at `$LLM_HOME/engines/llama.cpp-b13719`. All our
  local models use this one engine.
- **Model**: `$LLM_HOME/models/unsloth/Qwen3.8-27B-GGUF/Qwen3.8-27B-UD-Q4_K_XL.gguf`, 17.66 GB.

`~/llm/README.md` explains the folder and its rules. Check that the variable is set:

```sh
echo $LLM_HOME
```

```text
/home/<you>/llm
```

This part also uses code from earlier parts, without changing it: `build_messages` (1b), `response_format` (1a),
`cuad_txt` (1c) and `ContractFields` (1a).

## The big picture

Before this part, every model call went over the internet to OpenRouter, and each call had a price.

After this part:

```text
our code --(OpenAI-style JSON)--> OpenRouter --> a provider's GPUs     (paid per token)
our code --(OpenAI-style JSON)--> llama-server on localhost:8080 --> your RTX 3090   (free per token)
```

- **5a2** measures the options (thinking, context size, cache type, MTP, slots) on real contracts, and you choose.
- **5b** points our client at the local server through settings.
- **5c** runs all 52 dev contracts and compares with Qwen3.8 on OpenRouter and with DeepSeek V4 Flash.

## Remember this

> A local model is two things: an engine (the program) and a weights file (the model). Both are tools of the
> machine, like Node or Postgres, so the project only points at them and pins their versions. What fits on the GPU
> is simple math: the weights, plus the KV cache for your context, plus a little extra. Writing is slow (about 42
> tokens per second), so the number of output tokens decides how long a call takes.
>
> **Weights plus cache must fit. Output tokens decide the time.**

## Why

**The same model, at home.** In E1.1, Qwen3.8-27B on OpenRouter cost $0.883 for the dev run, the most of any model.
Its p95 was 209.8 s. The same weights can run on your GPU, with no price per token.

**Memory decides everything.** A model that does not fit in VRAM spills into normal memory, and then it gets very
slow. So you do the math before you start the server, not after.

**Pinning keeps the numbers honest.** A new llama.cpp build or a new file can change speed and answers. E5 must say
exactly which engine and which file made its numbers.

## Design decisions

- **The engine and the model live outside the project, and the project points at them.** They are big (17 GB),
  more than one project can use them, and they have their own versions. This is like Node or
  Postgres, not like an npm package. Other option: a copy inside `data/`. Then 17 GB is stored twice, and the two
  copies can become different without anyone noticing.
- **One machine folder, `$LLM_HOME`, with two rules.** Each engine build gets its own folder
  (`engines/llama.cpp-b13719`), so a new build never changes old numbers. Each model sits under its Hugging Face
  name (`models/unsloth/Qwen3.8-27B-GGUF/`), so the path says where it came from. `ls` shows what you have. Other
  option: loose files in `~/models` and an engine inside another project's folder. Then nobody can tell which
  build or file a project used.
- **The Makefile pins the engine.** `make llm` stops if the engine is not commit `525dba5`, which is release `b13719`.
  The model file is checked once with its sha256 (Step 1). Other option: check the sha256 on every start. That reads 17 GB each time.
- **llama.cpp, not Ollama.** Ollama is a friendly layer around the same kind of engine. It downloads and names
  models for you (`ollama pull`), but it hides the flags we must choose in 5a2: context size, cache type and slots.
  Other option: Ollama. It is easier, but you would set the same flags through its own settings, and learn less.
- **llama.cpp, not vLLM or SGLang.** Both are servers built for many users at once. They are very fast when 50 calls
  run together, because they share the GPU between calls (batching). For us:
  1. We have one user and one GPU. Our run sends a few calls at a time, not hundreds.
  2. They use other 4-bit formats (AWQ, GPTQ). Their GGUF support is limited, so we would download a new 17 GB file.
  3. vLLM takes 90% of VRAM at start by default. On 24 GiB, the long context we need would not fit easily.
  4. They install as large Python packages with PyTorch and their own CUDA libraries. llama.cpp is one program.

  Other option: vLLM, for a server that many people use at once. That is a "future work" topic, not our case.
- **Port 8080, only on localhost.** The API uses 8000, Vite 5173, Phoenix 6006. `--host 127.0.0.1` means only this
  PC can call it. This build's default port is 9931, so we always set `--port`.
- **One slot for now.** Without `-np`, the server makes 4 slots that share one cache (Break 1). 5a2 decides.
- **No test file in this part.** This part adds no Python code, only a Makefile target and commands. 5b adds the
  test, when our client learns to call the local server.

## Worked example

Real numbers from this PC. Guess before you open each box.

### Round 1: how long is one contract?

Kubient (Part 2) is a short contract: 2,409 prompt tokens. The server reads the prompt at about 1,400 tok/s, and
writes at about 42 tok/s. The model thinks first. Guess: how long does the call take?

<details><summary>Guess, then open</summary>

3 minutes 15 seconds. Reading the prompt took 1.7 s. Writing took 194 s: 8,152 output tokens, mostly thinking
(30,381 characters of it). The JSON answer itself is only about 1,200 characters.

So the prompt size almost does not matter. The output size decides the time.
</details>

### Round 2: the whole dev split

On OpenRouter, Qwen3.8 wrote 10.4k output tokens per contract at p50, and 18.2k at p95. Guess: how long does the
dev run (52 contracts) take on one slot at 42 tok/s?

<details><summary>Guess, then open</summary>

At p50: 10,400 / 42 is about 250 s, so about 4 minutes per contract. 52 contracts is about 3.6 hours. On
OpenRouter, the same run had p50 86.8 s per contract, and it ran 8 contracts at once.

This is why "thinking on or off" is the biggest decision in 5a2.
</details>

## Project setup

This part creates no files. It adds one Makefile target in Step 7. The machine looks like this:

```text
~/llm/                                   # $LLM_HOME, shared by every project
├── README.md                            # the layout and the everyday commands
├── engines/
│   └── llama.cpp-b13719/build/bin/      # the engine this project pins
│       ├── llama-server                 # the engine, as an HTTP server
│       └── llama-bench                  # the speed test
└── models/
    ├── SHA256SUMS                       # one hash per model file
    └── unsloth/Qwen3.8-27B-GGUF/
        └── Qwen3.8-27B-UD-Q4_K_XL.gguf  # the model, 17.66 GB
~/Desktop/repo/doc-intell-pipeline/
└── Makefile                             # Step 7 adds `make llm`, which builds its paths from $LLM_HOME
```

## Step 1: take stock of the machine

**Why.** Before you run a model, you check three things: the GPU, the engine and the model file.

Check the GPU:

```sh
nvidia-smi --query-gpu=name,memory.total,memory.used,memory.free --format=csv
```

```text
name, memory.total [MiB], memory.used [MiB], memory.free [MiB]
NVIDIA GeForce RTX 3090, 24576 MiB, 2130 MiB, 21982 MiB
```

Here, a desktop was open (the screen and its windows), and it used about 2.1 GiB. That memory is not for the model. Over SSH
with no desktop, `memory.used` is only about 30 MiB, so the model can have almost the whole card. Your
number changes with what is open: with few windows, it was only 638 MiB.

Check the engine:

```sh
$LLM_HOME/engines/llama.cpp-b13719/build/bin/llama-server --version
grep -E "^(GGML_CUDA|CMAKE_CUDA_ARCHITECTURES|GGML_CUDA_FA):" $LLM_HOME/engines/llama.cpp-b13719/build/CMakeCache.txt
```

```text
version: 1.2.0-dev (build 1, commit 525dba5)
built with GNU 13.3.0 for Linux x86_64
CMAKE_CUDA_ARCHITECTURES:UNINITIALIZED=86
GGML_CUDA:BOOL=ON
GGML_CUDA_FA:BOOL=ON
```

Here, read it like this:

1. **Commit `525dba5`** is the version. llama.cpp names each release `b` plus a number, and this commit is `b13719`.
   It says "build 1" because the folder was downloaded without its git history, so it cannot count the builds. That
   is why we pin the commit, not the build number.
2. **`GGML_CUDA=ON`** means it runs on the NVIDIA GPU. Without it, it runs on the CPU, and it is very slow.
3. **Architecture 86** is the RTX 3090's family (Ampere). The build made GPU code only for this card.
4. **`GGML_CUDA_FA=ON`** turns on flash attention: a faster and smaller way to use the KV cache.

Check the model file. `SHA256SUMS` holds the hash that Hugging Face shows on each file's page, and
`sha256sum -c` checks files against it. The `grep` picks only our model's line. Without it, the check reads
every model in the folder:

```sh
cd $LLM_HOME/models
ls -sh unsloth/Qwen3.8-27B-GGUF/*.gguf
grep Qwen3.8-27B-UD-Q4_K_XL SHA256SUMS | sha256sum -c -
cd - > /dev/null
```

```text
17G unsloth/Qwen3.8-27B-GGUF/Qwen3.8-27B-UD-Q4_K_XL.gguf
unsloth/Qwen3.8-27B-GGUF/Qwen3.8-27B-UD-Q4_K_XL.gguf: OK
```

`OK` means the file has the hash from Hugging Face (`2a5f3565...1211`). So the file is complete and not changed.
This is like `npm`'s `integrity` field in `package-lock.json`.

### How to manage engines and models

You will do these jobs again later, for this model or another one:

| Job | Command |
|---|---|
| See what uses the GPU | `nvidia-smi` (the list at the bottom shows each process and its memory) |
| List engines | `ls $LLM_HOME/engines` |
| List models | `find $LLM_HOME/models -name '*.gguf' -exec ls -lh {} +` |
| Get a model file | `uvx --from huggingface_hub hf download unsloth/Qwen3.8-27B-GGUF Qwen3.8-27B-Q4_K_M.gguf --local-dir $LLM_HOME/models/unsloth/Qwen3.8-27B-GGUF`, then add its hash to `SHA256SUMS` |
| Check all files (slow with many models) | `cd $LLM_HOME/models && sha256sum -c SHA256SUMS` |
| Remove a model | `rm` the file, and remove its line from `SHA256SUMS` (no registry to clean) |
| Add an engine build | `git clone --branch b<N>` into a new `$LLM_HOME/engines/llama.cpp-b<N>`, then the same `cmake` build (full command in `~/llm/README.md`) |
| Stop a server | Ctrl+C in its terminal, or `pkill -x llama-server` |

Do not `mv` an engine folder. The build saves its own full path inside `llama-server`, to find its libraries. A
moved copy stops working, so clone and build again in the new place.

Ollama does the same jobs with its own commands: `ollama pull`, `ollama list`, `ollama rm`, `ollama ps`. It keeps
the files in its own folder, with its own names. With llama.cpp, the files are plain files that you manage.

## Step 2: read the quant family

**Why.** You chose a file once already. Now you should be able to say why.

The 4-bit to 8-bit files for this model on Hugging Face (`unsloth/Qwen3.8-27B-GGUF`). BPW is the file size in bits,
divided by 27.32 billion weights:

| File | Size | BPW | What the name means |
|---|---|---|---|
| `UD-IQ4_XS` | 14.35 GB | 4.2 | "IQ": a newer, smarter 4-bit method. Smallest, slower on some GPUs |
| `UD-Q4_K_S` | 15.36 GB | 4.5 | "K": the common method. "S": small, more weights at 4 bits |
| `Q4_0` | 16.06 GB | 4.7 | the old, simple 4-bit method |
| `UD-Q4_K_M` | 16.56 GB | 4.9 | "M": medium. Some weights kept at 5 or 6 bits |
| **`UD-Q4_K_XL`** | **17.66 GB** | **5.2** | "XL": more weights kept at higher bits. **Your file** |
| `UD-Q5_K_M` | 19.87 GB | 5.8 | 5-bit |
| `UD-Q6_K` | 21.98 GB | 6.4 | 6-bit, very close to the original |
| `Q8_0` | 29.05 GB | 8.5 | 8-bit, almost the same as the original. Does not fit |
| (original, BF16) | about 54.6 GB | 16 | what OpenRouter's providers run, or close to it |

Here, the name has three parts:

1. **`Q4`**: the main number of bits.
2. **`_K_M`, `_K_XL`**: which weights get more bits. Some layers hurt quality more when they are small, so they keep
   more bits.
3. **`UD-`**: Unsloth's "dynamic" files. They choose the bits per layer from tests. Your server log shows the mix:
   `q4_K` 37 tensors, `q5_K` 199, `q6_K` 50, `q8_0` 119, and others.

So "4-bit" is a family name. Your file is really 5.17 bits per weight on average.

Guess: which files fit in 24 GiB with a 64k context? Do Step 3 first, then open the box.

<details><summary>Guess, then open</summary>

From the Step 3 math, with a q8_0 cache: about 5.1 GiB goes to everything but the weights (64k cache, extras, and
2.1 GiB for the desktop). Programs can use about 23.5 GiB of the card. That leaves about 18.4 GiB for the weights on
the GPU, and about 0.7 GiB of each file stays in normal memory.

- Every 4-bit file fits, with room to spare.
- `UD-Q5_K_M` (18.5 GiB) just fits on paper: it needs about 17.8 GiB on the GPU. Only about 0.6 GiB is left, so a few
  more open windows can break it. Over SSH with no desktop, about 2.7 GiB is left.
- `UD-Q6_K` (20.5 GiB) and `Q8_0` do not fit.

This is paper math only. 5a2 measures the real numbers for your file.
</details>

## Step 3: the memory budget on paper

**Why.** You can know if a setup fits before you start it.

The GPU holds four things:

1. **The weights.** About the file size. llama.cpp keeps one table (the token list, 682 MiB) in normal memory.
2. **The KV cache.** It grows with the context.
3. **A fixed state** for the model's other layers (see below).
4. **Work buffers**, and CUDA's own memory. A few hundred MiB.

The KV cache size comes from the model's `config.json` on Hugging Face:

```text
num_hidden_layers     64
layer_types           3 "linear_attention", then 1 "full_attention", and again (16 full of 64)
num_key_value_heads   4
head_dim              256
```

The rule, per token:

```text
KV bytes per token = layers with a KV cache  x 2 (K and V) x KV heads x head size x bytes per number
                   = 16                      x 2           x 4        x 256       x 2 (f16)
                   = 65,536 bytes = 64 KiB
```

Qwen3.8 is a **hybrid** model. Only 1 layer in 4 uses full attention, which needs a KV cache. The other 48 layers
use "linear attention". They keep a small state of a fixed size, about 150 MiB, for any length of contract. A normal
64-layer model would need 4 times more cache.

So, for a few context sizes:

| Context | KV cache, f16 | KV cache, q8_0 (about half) |
|---|---|---|
| 32k (32,768) | 2,048 MiB | 1,088 MiB |
| **64k (65,536)** | 4,096 MiB | **2,176 MiB** |
| 96k | 6,144 MiB | 3,264 MiB |
| 128k | 8,192 MiB | 4,352 MiB |

### What f16 and q8_0 mean

For each token it reads, the model saves two lists of numbers in each of the 16 layers: **K** (key: how to find this
token later) and **V** (value: what this token says). To write the next word, it looks back at all of them. Without the
cache, it would have to work them out again for every new word.

The question is how to store each number:

- **f16**: a decimal number in 16 bits (2 bytes). This is the default.
- **q8_0**: a whole number from -127 to 127 in 8 bits (1 byte). Each group of 32 numbers also shares one **scale**, to
  turn the whole numbers back into decimals.

A small example, with a group of 3 numbers:

```text
f16 numbers      0.500    -1.270    0.034
scale            1.270 / 127 = 0.01            (the biggest number, divided by 127)
q8_0 stores      50       -127      3          (each number / scale, rounded)
read back        0.50     -1.27     0.03       (0.034 became 0.03: a small error)
```

It is like saving prices as whole cents: smaller and simpler, but anything below one cent is lost.

So 32 numbers need 64 bytes in f16, and 34 bytes in q8_0 (32, plus 2 for the scale). That is 53%, and it is why 64k goes
from 4,096 to 2,176 MiB.

Do not mix this up with `Q4_K_XL` in the file name. That is how the **weights** are stored, and it is fixed when you
download the file. The **cache** type is a choice you make each time you start the server, with `-ctk` (K) and `-ctv` (V).

The small errors may cost a little quality, and turning the numbers back costs a little time. 5a2 (Step 6) measures both.

Your guess for the setup in Step 4 (64k, q8_0): at most 16.4 GiB of weights + 2.1 GiB of cache + a little. About
19 GiB, or a bit less.

## Step 4: the first start

**Why.** Now you check the paper math against the real server.

This is a **starting setup**: 64k context, one slot, q8_0 cache. It fits on this GPU, even with a desktop open. 5a2
measures it against the other options.

Open a terminal on the PC (an SSH window is fine) and start the server. `-lv 4` prints more log lines, and `tee`
saves them in a file too:

```sh
$LLM_HOME/engines/llama.cpp-b13719/build/bin/llama-server \
  -m $LLM_HOME/models/unsloth/Qwen3.8-27B-GGUF/Qwen3.8-27B-UD-Q4_K_XL.gguf --alias qwen3.8-27b-local \
  --host 127.0.0.1 --port 8080 -ngl 99 -fa on -c 65536 -np 1 -ctk q8_0 -ctv q8_0 -lv 4 2>&1 | tee /tmp/llm.log
```

Here, each flag:

1. **`-m`**: the model file. **`--alias`**: the model name that the API shows.
2. **`--host 127.0.0.1 --port 8080`**: only this PC can call it, on port 8080.
3. **`-ngl 99`**: put all layers on the GPU (99 is "more than the model has").
4. **`-fa on`**: flash attention on.
5. **`-c 65536`**: the context, 64k. **`-np 1`**: one slot.
6. **`-ctk q8_0 -ctv q8_0`**: store the K half and the V half of the cache as q8_0.

The server is ready after a few seconds, when it prints `listening on http://127.0.0.1:8080`. Leave it running.

In a second terminal, find the memory lines:

```sh
grep -E "model buffer size|llama_kv_cache: size|RS buffer size|CUDA0 compute buffer|n_slots" /tmp/llm.log
nvidia-smi --query-gpu=memory.used --format=csv,noheader
```

```text
0.01.176.719 I load_tensors:   CPU_Mapped model buffer size =   682.03 MiB
0.01.176.719 I load_tensors:        CUDA0 model buffer size = 15814.06 MiB
0.02.447.499 I llama_kv_cache: size = 2176.00 MiB ( 65536 cells,  16 layers,  1/1 seqs), K (q8_0): 1088.00 MiB, V (q8_0): 1088.00 MiB
0.02.448.402 I llama_memory_recurrent:      CUDA0 RS buffer size =   149.62 MiB
0.02.517.912 I sched_reserve:      CUDA0 compute buffer size =   410.06 MiB
0.02.623.443 I srv    load_model: initializing, n_slots = 1, n_ctx_slot = 65536, kv_unified = 'false'
18898 MiB
```

We measured this with no desktop open. With your desktop, the last line is about 2 to 3 GiB higher.

Here, compare with your paper budget:

| Part | Paper | Log |
|---|---|---|
| Weights on the GPU (`CUDA0 model buffer`) | at most 16.4 GiB | 15,814 MiB (the 682 MiB token table stays in normal memory) |
| KV cache, 64k, q8_0 | 2,176 MiB, 16 layers | 2,176.00 MiB, "16 layers" |
| Fixed state (`RS buffer`) | about 150 MiB | 149.62 MiB |
| Work buffer | a few hundred MiB | 410 MiB |
| Total, with CUDA's memory | about 19 GiB | 18,862 MiB (18.4 GiB) for the server |

The KV line matches to the MiB. The math from `config.json` was right. With a 2.1 GiB
desktop, about 3 GiB of the GPU is still free.

## Step 5: talk to it like an API

**Why.** Our client already speaks this API. Here you see the same routes from the terminal.

In the second terminal:

```sh
curl -s localhost:8080/health; echo
curl -s localhost:8080/v1/models | python3 -c "import json,sys; print([m['id'] for m in json.load(sys.stdin)['data']])"
```

```text
{"status":"ok"}
['qwen3.8-27b-local']
```

Now one small chat call. The answer has `timings`, which OpenRouter does not send:

```sh
curl -s localhost:8080/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"qwen3.8-27b-local","messages":[{"role":"user","content":"In one sentence: what is a non-compete clause?"}],"temperature":0}' | python3 -c "
import json,sys; r=json.load(sys.stdin); m=r['choices'][0]['message']
print('reasoning chars:', len(m.get('reasoning_content') or ''))
print('content:', m['content'])
print('usage:', r['usage'])
print('timings:', {k: round(v,1) for k,v in r['timings'].items() if k in ('prompt_n','prompt_per_second','predicted_n','predicted_per_second')})"
```

```text
reasoning chars: 123
content: A non-compete clause is a contract provision that restricts a person, usually an employee or business seller, from working for or starting a competing business for a specified time and geographic area.
usage: {'completion_tokens': 71, 'prompt_tokens': 64, 'total_tokens': 135, 'prompt_tokens_details': {'cached_tokens': 0}}
timings: {'prompt_n': 64, 'prompt_per_second': 245.2, 'predicted_n': 71, 'predicted_per_second': 44.2}
```

Here, read it like this:

1. **`reasoning_content`** holds the thinking. The server splits it from the answer, so `content` is clean.
2. **44 tok/s** output: this is the writing speed.
3. **245 tok/s** prompt: low here, because 64 tokens is too few to keep the GPU busy. Long prompts read at about
   1,400 tok/s.

### llama-server, next to an Express server

| | Your Express app | `llama-server` |
|---|---|---|
| Start | `node server.js` | `llama-server -m model.gguf` |
| Port | `app.listen(3000)` | `--port 8080` |
| Routes | `app.post('/api/...')` | `/health`, `/v1/models`, `/v1/chat/completions` (fixed) |
| Loaded once at start | the DB connection pool | the 17 GB of weights, into VRAM |
| Calls at the same time | the event loop takes many | the slots: one slot, one call. More calls wait |
| Most memory goes to | the heap | the weights and the KV cache, on the GPU |

The big difference: one call to Express takes milliseconds. One call here keeps the GPU busy for minutes.

## Step 6: one real contract, with our JSON schema

**Why.** This is the call that 5b and 5c will make 52 times. It must give JSON that fits `ContractFields`.

Build the request body with the project's own prompt and schema. Nothing in `src/` changes:

```sh
uv run python - <<'EOF'
import json
from pathlib import Path

from docintel.core.llm import response_format
from docintel.domain.extract.extract import build_messages
from docintel.domain.schema.fields import ContractFields
from docintel.evals.runner import cuad_txt
from docintel.evals.store import connect

with connect() as con:
    doc_id = con.execute("SELECT doc_id FROM contracts WHERE doc_id LIKE 'KUBIENT%Part2'").fetchone()[0]
    text = cuad_txt(con, doc_id)
body = {
    "model": "qwen3.8-27b-local",
    "messages": build_messages(text, "v1"),
    "response_format": response_format(ContractFields),
    "temperature": 0,
}
Path("/tmp/kubient-body.json").write_text(json.dumps(body))
print(doc_id, len(text), "chars")
EOF
```

*Python here: [`uv run python -` with a heredoc](./py/phase-5a.md#py-1) · [a dict to a JSON file](./py/phase-5a.md#py-2).*

```text
KUBIENT,INC_07_02_2020-EX-10.14-MASTER SERVICES AGREEMENT_Part2 7600 chars
```

Here, we:

1. Read the contract text from DuckDB, as the runner does.
2. Build the same messages as prompt v1, and the same `response_format` that OpenRouter gets.
3. Save the body to a file, so `curl` can send it.

In a third terminal, you can watch the GPU memory while the call runs:

```sh
nvidia-smi --query-gpu=memory.used --format=csv,noheader -l 1
```

Send it. Guess first how long it takes (Round 1 has the answer):

```sh
time curl -s localhost:8080/v1/chat/completions -H 'Content-Type: application/json' \
  -d @/tmp/kubient-body.json > /tmp/kubient-answer.json
```

```text
real	3m15.291s
```

The whole GPU went up to 18,914 MiB at most, from 18,898. The cache was already reserved at start, so it hardly moved.

Now check the answer with Pydantic, as our client does:

```sh
uv run python - <<'EOF'
import json
from pathlib import Path

from docintel.domain.schema.fields import ContractFields

r = json.loads(Path("/tmp/kubient-answer.json").read_text())
msg, t = r["choices"][0]["message"], r["timings"]
print("finish:", r["choices"][0]["finish_reason"])
print("thinking chars:", len(msg.get("reasoning_content") or ""))
print("tokens: prompt", r["usage"]["prompt_tokens"], "| output", r["usage"]["completion_tokens"])
print("speed: prompt", round(t["prompt_per_second"]), "tok/s | output", round(t["predicted_per_second"], 1), "tok/s")
answer = ContractFields.model_validate_json(msg["content"])
print("fits the schema. found:", [name for name, field in answer if field.found])
EOF
```

*Python here: [looping over a Pydantic model](./py/phase-5a.md#py-3).*

```text
finish: stop
thinking chars: 30381
tokens: prompt 2409 | output 8152
speed: prompt 1395 tok/s | output 42.1 tok/s
fits the schema. found: ['parties', 'agreement_date']
```

Here, read it like this:

1. **`finish: stop`**: the model ended by itself. It did not run out of room.
2. **The JSON fits `ContractFields`.** The engine follows the schema in the answer, even with thinking on.
3. **Found: parties and agreement date.** The lawyers' labels for this contract have exactly these two. Qwen3.8 on
   OpenRouter also found these two, and its 12 `found` flags are the same as the local ones.

One contract proves nothing about quality. That is 5c's job, on 52 contracts.

## Step 7: `make llm`

**Why.** One short command, with the pinned engine and the paths in one place.

Stop the server from Step 4 with Ctrl+C. Then write the target yourself. Put the variables near the top of the
`Makefile`, add `llm` to the `.PHONY` line, and add the target next to `phoenix`. Use the Step 4 flags.

<details><summary>Reference (open after you write yours)</summary>

```make
LLM_HOME ?= $(HOME)/llm
LLAMA_TAG := b13719
LLAMA_COMMIT := 525dba5
LLAMA_SERVER ?= $(LLM_HOME)/engines/llama.cpp-$(LLAMA_TAG)/build/bin/llama-server
LLM_MODEL ?= $(LLM_HOME)/models/unsloth/Qwen3.8-27B-GGUF/Qwen3.8-27B-UD-Q4_K_XL.gguf

llm:  ## serve the local model on http://localhost:8080 (needs llama.cpp b13719 and the model file)
	@$(LLAMA_SERVER) --version 2>&1 | grep -q "commit $(LLAMA_COMMIT)" || \
	  { echo "expected llama.cpp $(LLAMA_TAG) (commit $(LLAMA_COMMIT)) at $(LLAMA_SERVER)"; exit 1; }
	$(LLAMA_SERVER) -m $(LLM_MODEL) --alias qwen3.8-27b-local --host 127.0.0.1 --port 8080 \
	  -ngl 99 -fa on -c 65536 -np 1 -ctk q8_0 -ctv q8_0
```

Here, we:

1. Use `?=`: the value is a default. Make reads environment variables too, so `LLM_HOME` from `~/.bashrc` wins,
   and `$(HOME)/llm` is only the backup. `make llm LLM_MODEL=$LLM_HOME/models/<org>/<repo>/other.gguf` changes the
   model for one run. In JS terms, it is `process.env.LLM_MODEL ?? '...'`.
2. Build every path from `LLM_HOME`. The engine folder name uses `LLAMA_TAG`, and `LLAMA_COMMIT` is the same release as
   a commit. Change both lines together.
3. Check the commit first. `grep -q` finds the text without printing it. If the engine is wrong, `make` stops with a
   clear message.
4. Leave out `-lv 4`: the normal log is enough every day.
</details>

Checkpoint. Start it, and call it from a second terminal:

```sh
make llm
```

```sh
curl -s localhost:8080/health; echo
```

```text
{"status":"ok"}
```

Now check that the pin works. Point the variable at a different program:

```sh
make llm LLAMA_SERVER=/bin/echo
```

```text
expected llama.cpp b13719 (commit 525dba5) at /bin/echo
make: *** [Makefile:6: llm] Error 1
```

Your line number will be different. To use the server from another computer, add `-L 8080:localhost:8080` to your `ssh`
command, or a `LocalForward 8080 localhost:8080` line to `~/.ssh/config`.

## Break it on purpose

**Break 1: forget `-np 1`.** Start the server without `-np 1`. Guess: how many slots does it make?

<details><summary>What you see</summary>

```text
0.02.599.581 I srv    load_model: initializing, n_slots = 4, n_ctx_slot = 65536, kv_unified = 'true'
```

`n_slots = 4` and `kv_unified = 'true'`: 4 slots share one 64k cache. One call alone still gets the full 64k. But
4 calls at once must share it, and a long contract can run out of room in the middle. 5a2 decides the slots on
purpose.
</details>

**Break 2: a context that is too small.** Start the server with `-c 4096 -np 1`, and send `/tmp/kubient-body.json`
again. Then read the answer:

```sh
python3 -c "
import json; r=json.load(open('/tmp/kubient-answer.json')); m=r['choices'][0]['message']
print('finish:', r['choices'][0]['finish_reason'], '| content chars:', len(m['content'] or ''), '| reasoning chars:', len(m.get('reasoning_content') or ''), '| usage:', r['usage']['completion_tokens'])"
```

The prompt is only 2,409 tokens, so it fits. Guess: what comes back?

<details><summary>What you see</summary>

```text
finish: length | content chars: 0 | reasoning chars: 6636 | usage: 1687
```

The call ends after 41 s, with `finish: length`. Only 1,687 tokens were left after the prompt. The model spent all
of them on thinking, and wrote no JSON at all. Pydantic would fail on the empty answer.

This is the same failure as the 2 vision pages in E3: "an empty answer after the model spent all its tokens on
hidden thinking". The context must hold the prompt, all the thinking and the answer.
</details>

Start the server again with the Step 7 flags when you are done.

## Experiment

This part makes no `run_id`, and no entry of its own. The numbers here measure the PC, not the quality of the
answers. 5a2 writes the chosen setup into `EXPERIMENTS.md` as a note for E5.

## Gotchas

- **One model server at a time.** Two copies need about 37 GiB, and the GPU has 24. Stop the old one first.
- **GB is not GiB.** Hugging Face says 17.66 GB. llama.cpp says 16.44 GiB. It is the same file.
- **Set the port.** This build's default is 9931, not 8080.
- **A call can look stuck.** A contract with thinking takes minutes, and `curl` prints nothing until the end. Watch
  `nvidia-smi` or the server log to see it working.

## Explain back, then commit

Explain to Claude in a few sentences:

- Why the engine and the model file live outside the project, and how the project pins them.
- What `UD-Q4_K_XL` means, and why your file is 5.17 bits per weight and not 4.
- The KV cache math: where 64 KiB per token comes from, and why only 16 layers count.
- The Step 6 numbers: why the prompt took 1.7 s and the answer 194 s.
- Why llama.cpp, and not Ollama, vLLM or SGLang, for this project.
- Your `make llm` target: what `?=` does, and what the commit check protects.

Then:

```sh
git status
git add Makefile
git commit -m "phase 5a: make llm serves the local model"
```

## Conclusion

The local model runs on your GPU, it speaks the same API as OpenRouter, and it gives JSON that fits our schema. You
know what fits in 24 GiB, and why. Go back through the objectives and check each one without notes. Then answer:

1. A friend has a 16 GiB GPU. Which file from Step 2 could they run with a 32k context?
2. The model wrote 8,152 tokens for 2 fields. Where did most of the 3 minutes go, and what would make it faster?

Looking for more challenges? Try these (optional):

1. Download `UD-Q4_K_M` (16.56 GB), and send the Kubient body to it. Are the answers the same?
2. Run `llama-bench` with `-d 32768`. How much slower is writing when the cache is full?

Checklist (`../PLAN.md`): **Structured outputs** (the same JSON schema, now on a local engine). **Cost and latency
tracking** (tokens per second, and where the time goes). Next: 5a2.
