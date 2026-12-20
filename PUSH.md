# 推送到 GitHub 操作指南

> 本机仓库已初始化完成，提交身份为 `xiangchen290 <2572244600@qq.com>`，共 13 个文件待推送。
> 大视频与模型权重已在 `.gitignore` 中排除，不纳入仓库。

## 一、网络前提

国内直连 `github.com` / `codeload.github.com` 经常超时。推送前先确认能打开：

- https://github.com/new （建仓库页面）

若打不开，先开启系统代理 / 加速器，再继续。

## 二、在网页创建空仓库

1. 打开 https://github.com/new
2. 填写：
   - Repository name：`vehicle-counter-yolo`
   - Description：`基于 YOLOv8 的车辆自动计数系统`
   - 选 **Public**
   - **不要**勾选 README / .gitignore / license
3. 点 **Create repository**

## 三、命令行关联并推送

在项目目录打开 PowerShell（git 完整路径：`C:\Program Files\Git\cmd\git.exe`）：

```powershell
cd "C:\Users\你說的對\Doubao\chats\2026-12-20\new-chat\vehicle-counter-yolo"

# 关联远端仓库（把用户名换成你自己的，这里已是 xiangchen290）
git remote add origin https://github.com/xiangchen290/vehicle-counter-yolo.git

# 推送 main 分支
git push -u origin main
```

### 登录方式

- 首次推送会弹出登录窗口：选择 **Sign in with browser** 走浏览器授权；
- 若要求输入密码，不能填登录密码，需要用 **Personal Access Token**：
  GitHub → 右上头像 → Settings → Developer settings → Personal access tokens → Tokens (classic) → Generate new token，勾选 `repo` 权限，生成后把令牌当密码粘贴。

## 四、推送后核对

```powershell
git remote -v       # 确认远端地址
git log --oneline  # 确认提交记录
```

浏览器刷新仓库页面，能看到 `vehicle_counter.py`、`config.yaml`、`docs/实验报告.md`、`README.md` 等即成功。

## 五、未纳入 git 的本地文件（按需手动上传）

| 文件 | 说明 |
| --- | --- |
| `models/yolov8n.pt` | 模型权重（6.4MB，README 已说明获取方式） |
| `data/traffic.mp4` | 原始车流视频（36MB） |
| `output/counted.mp4` | 标注演示视频（40MB） |

作业若要求附演示视频，可在仓库页面手动上传 `output/counted.mp4`，或在 README 中放网盘链接。

## 仓库地址（推送成功后）

`https://github.com/xiangchen290/vehicle-counter-yolo`
