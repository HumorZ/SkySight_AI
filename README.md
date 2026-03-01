# 空景智巡 SkySight AI - 无人机电力巡检 AI 助手

[English Version](#english-version)

**空景智巡 (SkySight AI)** 是一款基于大语言模型（LLM）和计算机视觉（CV）技术的智能电力巡检分析系统。它能够自动识别无人机巡检照片中的电力设备及其缺陷，生成专业的巡检分析报告，并提供智能 Agent 进行交互式问答，辅助电力运维人员高效决策。

**开发者**: 喻志豪 (Yu Zhihao)

---

## 🌟 核心功能

- **智能视觉分析**: 自动识别输电导线、绝缘子、杆塔等电力设备，并精准检测异物挂载、伞裙破损、导线散股等多种缺陷。
- **专业报告生成**: 生成包含缺陷严重程度、处理紧急程度、受影响部件、风险评估及专家建议的结构化报告。
- **智能巡检 Agent**: 支持基于图片和报告背景的流式对话，协助分析缺陷详情、评估维修方案或提供专业建议。

## 🛠️ 技术栈

- **前端**: Vue 3, Tailwind CSS, Font Awesome
- **后端**: Flask (Python), OpenAI SDK (接入火山引擎大模型)
- **分析引擎**: 多模态大语言模型 (VLM) + Few-Shot Prompting 优化

## 🚀 快速开始

### 1. 环境准备
确保已安装 Python 3.8+。

### 2. 安装依赖
```bash
pip install -r requirements.txt
```

### 3. 配置文件
在 `config/config.json` 中配置您的 API 密钥：
```json
{
  "api_key": "YOUR_API_KEY",
  "base_url": "https://ark.cn-beijing.volces.com/api/v3/",
  "model": "YOUR_ENDPOINT_ID"
}
```

### 4. 运行项目
```bash
cd backend
python app.py
```
访问 `http://localhost:5001` 即可进入系统。

---

<h2 id="english-version">English Version</h2>

**SkySight AI** is an intelligent power inspection analysis system powered by Large Language Models (LLM) and Computer Vision (CV). It automatically identifies power equipment and defects from drone inspection photos, generates professional analysis reports, and provides an AI Agent for interactive Q&A to assist maintenance personnel in decision-making.

**Developer**: Yu Zhihao

### 🌟 Key Features
- **Intelligent Vision Analysis**: Detects power equipment like lines, insulators, and towers, identifying defects such as foreign objects, broken skirts, and loose strands.
- **Professional Report Generation**: Provides structured reports with severity, urgency, affected components, risk assessment, and expert recommendations.
- **Intelligent Inspection Agent**: Supports streaming dialogue based on images and report context, helping analyze defect details, evaluate repair options, or provide professional advice.

### 🛠️ Tech Stack
- **Frontend**: Vue 3, Tailwind CSS, Font Awesome
- **Backend**: Flask (Python), OpenAI SDK (VolcEngine Ark)
- **Engine**: Multimodal VLM + Few-Shot Prompting

### 🚀 Quick Start
1. **Install Dependencies**: `pip install -r requirements.txt`
2. **Configure**: Set your API key in `config/config.json`.
3. **Run**: Execute `python backend/app.py` and visit `http://localhost:5001`.
