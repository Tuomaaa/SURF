# 在 RHIT CSSE Slurm cluster 上提交训练 job：注意事项

整理时间 2026-12-05，来源是 SO-101 项目在 2026-10-24 实际踩过的坑。写给两个 Claude session：Thomas 的 Ubuntu 录数据机，和 Rose laptop（Windows）。
标「未确认」的条目当时没有验证过，用之前先查。

## 0. SURF 项目专用（Rose laptop session 补充，2026-12-05）

- SURF 的路径用 `~/surf/`，不放在 `~/so101/`：脚本在 `~/surf/cluster/train_smolvla.sbatch`（repo 里是 `policy/cluster/train_smolvla.sbatch`），数据放 `~/surf/data/<DS>`，输出到 `~/surf/outputs/smolvla_<DS>_<jobid>`。脚本找不到 `~/surf/data/<DS>` 时会退回 `~/so101/data/<DS>`。
- `lerobot[smolvla,async]==0.4.4` 已经装进 `lerobot` env（11-30），`smolvla_base` 和 SmolVLM2-500M 的权重已经缓存。50 步冒烟测试（job 48060，数据 sisyphus_2a）通过。
- 录好的数据集从 Ubuntu 传到 cluster，只能由 Rose laptop session 用 `scp -3` 中转（见第 1 节）。Ubuntu session 录完以后告诉 Rose laptop session 数据集的路径。
- `train_smolvla.sbatch` 默认 20000 步、每 5000 步存一次 checkpoint。SmolVLA 一个 checkpoint 是几个 GB，训练完把用不到的清掉。

## 1. 谁能连到 cluster

| 机器 | 能不能连 cluster | 说明 |
|---|---|---|
| Rose laptop（Windows，`C:\Users\panh3`） | 能，先连 GlobalProtect | ed25519 key（注释 `panh3@rose-hulman.edu`）已经加到 cluster 的 `~/.ssh/authorized_keys`，ssh / scp 不用输密码 |
| Ubuntu 录数据机（`tuostmm@192.168.68.56`，家里 WiFi `188WiFi`） | **不能** | 没装 VPN，连 `slurm.csse.rose-hulman.edu` 这个域名都解析不了。Thomas 不想在 Ubuntu 上折腾学校的 Microsoft 认证 |

- Cluster 地址：`panh3@slurm.csse.rose-hulman.edu`（Debian 12 login node）。网页版 Open OnDemand：`https://hpc.csse.rose-hulman.edu/`（也要 VPN），可以开 terminal、看文件、看 job。
- GlobalProtect 是 split tunnel：连着 VPN 也能同时连到家里局域网的 Ubuntu。
- Rose laptop 的同一把 key 也加进了 Ubuntu 的 `authorized_keys`，laptop → Ubuntu 也免密。Ubuntu 的 IP 可能会变（路由器重启后），到时候在 Ubuntu 上用 `hostname -I` 查。

### 数据 / 脚本怎么在 Ubuntu 和 cluster 之间传

Ubuntu 和 cluster 不能直接互连，所以一律**在 Rose laptop 上**用 `scp -3` 中转（文件经过 laptop，不落地）：

```
scp -3 -r tuostmm@192.168.68.56:<ubuntu 上的路径> panh3@slurm.csse.rose-hulman.edu:<cluster 上的路径>
scp -3 -r panh3@slurm.csse.rose-hulman.edu:<cluster 上的路径> tuostmm@192.168.68.56:<ubuntu 上的路径>
```

- 冒号后面不以 `/` 开头的路径，是相对于各自的 home。
- 在 PowerShell 5 里，**不要用管道传二进制数据**（比如 `ssh ... tar | ssh ... tar`），会把数据弄坏。真要用管道，就套一层 `cmd /c "..."`。
- 传完之后用 `md5sum` 对比两边。cluster 是 NFS，`du` 显示的大小比本地大，这是正常的，以 checksum 为准。

## 2. Agent 权限上的坑（10-24 实际遇到的）

- **密码只能由 Thomas 本人输入**，不要替他输，也不要写进任何文件。现在 Rose laptop 已经免密，正常情况下不会再遇到密码提示。
- Session 没法往 Thomas 自己开的 terminal tab 里打字，只能用它自己开的 tab。
- Rose laptop session 当时用的是 auto mode，跨机器 scp 被 classifier 拦过（「remote shell write」），后来 Thomas 改成了 bypass。被拦了就停下来告诉 Thomas，不要换别的办法绕过去。
- 改远程机器登录权限的操作（加 / 删 `authorized_keys` 之类）不要让 agent 代做，交给 Thomas 自己做。

## 3. Slurm

| | |
|---|---|
| GPU partition | `gpu`：**gus** 6x NVIDIA L40S（48GB），**gebru** 8x Quadro RTX 6000（24GB，Turing 架构）。`debug-gpu`：只有 gebru |
| CPU partition | `cpu` / `debug-cpu`（floyd、gauss、hopper、noether） |
| gres 写法 | `--partition=gpu --gres=gpu:nvidia_l40s:1`（指定 L40S）。也有 `shard`，当时没用过 |
| Time limit | 每个 job 最长 1 天（`1-00:00:00`） |
| 账号权限 | `panh3` 能用 `gpu` partition（`srun -p gpu -w gus` 测试通过） |

- **VLA 尽量用 L40S。** Quadro RTX 6000 是 Turing 架构，不支持 bf16，显存也只有 24GB，pi0 / pi0.5 这类大模型放不下或者跑得很慢。
- 这是课程共用的机器，同学也在用。不要一次占好几张卡，也不要提交长时间空等的 interactive GPU job（OnDemand 里带 GPU 的 Code Server 也算）。**训练一律用 `sbatch`**。
- 不要在 OnDemand 的 Code Server 里直接跑训练：浏览器关掉或者超时，训练就断了。
- 先跑一个很短的冒烟测试（比如 200 步），确认环境、数据、GPU 都通了，再提交正式训练。一次只引入一个新的不确定因素。
- 看进度：`watch -n 30 'squeue -u panh3; tail -3 $(ls -t ~/*.out | head -1)'`（Ctrl-C 只是退出查看，不会停掉 job）。
- 除非 Thomas 明确说，否则不要 `scancel`，也不要碰别人的 job。

## 4. 存储

- `/home` 和 `/work` 是同一个 NFS（sc1-nfs），10-24 时还剩约 13T。没有 `quota` 命令，个人配额**未确认**。
- `/work/panh3` 不存在，统一放在 home（`~/so101/...` 这种结构）。
- `/work/cssema416/` 是 CSSE/MA 416 课程的共享目录，课程以外的项目不要放进去。
- Checkpoint 很占空间：ACT（52M 参数）带 optimizer state 的一个 checkpoint 约 590MB，SmolVLA（450M）预计要几个 GB。`--save_freq` 别设太密，用不到的旧 checkpoint 要清理。拿回本地做 inference 时，只传 `checkpoints/<step>/pretrained_model`（不含 optimizer）。

## 5. 软件环境

- Login node 上**没有** conda、`module`、`curl`。有系统自带的 `python3` 3.11.2。`wget` **未确认**（`setup_env.sh` 里有 python urllib 作为后备）。
- **网络**：login node 和 gus compute node 都能访问 PyPI、huggingface.co、GitHub（10-24 测试都返回 200）。所以可以直接 `pip install`，也能在 job 里下载 HF 模型。
- 环境装在 `~/miniforge3`，env 名 `lerobot`，Python 3.10，**lerobot 0.4.4 + torch 2.10.0（cu128）+ torchvision 0.25.0 + torchcodec 0.10.0**，版本跟 Ubuntu 完全一致，checkpoint 拿回去才不会出兼容问题。安装脚本：`~/so101/cluster/setup_env.sh`。
- **ffmpeg 一定要锁 `ffmpeg=7`**（conda-forge）。不锁版本会装到 FFmpeg 9（`libavutil.so.61`），torchcodec 0.10 只支持 4 到 8，读视频时报 `Could not load libtorchcodec`。
- **sbatch 里要 `export LD_LIBRARY_PATH="$CONDA_PREFIX/lib:$LD_LIBRARY_PATH"`**：cluster 系统里没有 ffmpeg，不加这行 torchcodec 找不到 env 里的 ffmpeg 库。
- VLA 需要额外装 `pip install 'lerobot[smolvla]==0.4.4'`（会新增 transformers 4.57.6、tokenizers、num2words）。版本跟 lerobot 锁在一起，不要单独升级 transformers。
- HF 模型默认缓存在 `~/.cache/huggingface`。Thomas **没有 HF 账号 / token**：`lerobot/smolvla_base` 这种公开模型可以直接下载；需要授权的 gated 模型（比如 PaliGemma 系列，pi0 / pi0.5 依赖它）要先让 Thomas 决定要不要注册账号。token 只能由他自己用 `hf auth login` 设置。

## 6. 现成的脚本（Ubuntu `~/so101/cluster/`，cluster 上同路径）

- `setup_env.sh`：装 miniforge 和 lerobot env（已锁 ffmpeg=7）
- `train_act.sbatch`：`-p gpu --gres=gpu:nvidia_l40s:1 -c 8 --mem=32G -t 12:00:00`，log 写到 `~/%x-%j.out`。用法：`STEPS=200 DS=<dataset 名> sbatch ~/so101/cluster/train_act.sbatch`。VLA 可以照着改 `--policy.type` / `--policy.path`
- `plot_loss.py`：只用标准库，从 log 里抽出 loss 画成 SVG（log 刻度 + EMA），可以同时传多个 log 对比

`lerobot-train` 参数提醒（0.4.4）：`--dataset.root` 要指向 dataset 目录本身；没有 HF 账号就加 `--policy.push_to_hub=false`；`--wandb.enable=false`。

## 7. 参考数据

- ACT（52M），L40S，batch 8：约 0.07s/step，100k 步约 2 小时。
- SmolVLA 推理（本地 MX450 2GB，1 个相机）：每个 chunk 0.73s（flow 10 步）。CPU 15s，不可用。这是推理数据，训练速度在 cluster 上**还没测过**。
