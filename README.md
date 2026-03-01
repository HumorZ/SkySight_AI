# 树障点云数据的智能分析问数助手

[English Version](./README_EN.md)

这是一个基于 Web 的 3D 点云分析工具，专为电力线路树障（树木障碍）缺陷检测和智能分析而设计。通过集成大语言模型（LLM）和点云处理算法，用户可以通过自然语言对话对 3D 点云数据进行深度分析。

## 主要功能

- **3D 点云可视化**: 支持加载和展示 PLY 格式的 3D 点云数据（如电力线、树木、地面）。
- **智能对话分析**: 通过 AI 助手，用户可以咨询关于点云密度、树障风险、电力线距离等专业问题。
- **自动加载与替换**: 页面启动时自动加载默认树障场景（`03_danger_tree_obstacle.ply`），并支持用户上传自定义数据进行实时分析。
- **全平台适配**: 优化了 PC 端（默认展开对话框）和移动端（引导式对话图标）的交互体验。
- **自动化工具集成**: 后端集成了点云统计、缺陷检测、距离测量等专业分析工具。

## 快速开始

### 1. 环境准备
- Python 3.12+
- 已安装 `pip`

### 2. 安装依赖
```bash
pip install -r requirements.txt
```

### 3. 配置
在 `config/config.json` 中配置您的 API 密钥和模型信息（请参考 `config/config.json.example`）。

### 4. 启动服务
```bash
# 前台启动
python3 server.py

# 后台启动 (推荐)
nohup python3 server.py > server.log 2>&1 &
```
访问地址: `http://localhost:8080`

## 技术栈

- **前端**: Three.js (3D 渲染), OrbitControls, Marked.js
- **后端**: Flask (Python), LangChain/LangGraph (AI 编排)
- **数据格式**: PLY (Polygon File Format)

---
*开发者: 喻志豪 (AI 应用测试工程师)*
