from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import requests
import json
import os
import time
import datetime

app = Flask(__name__, static_folder='../', static_url_path='')
CORS(app)

@app.route('/tests/<path:filename>')
def serve_test_images(filename):
    return send_from_directory('../tests', filename)

@app.route('/')
def index():
    return send_from_directory('../', 'index.html')

# Load configuration
try:
    CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'config.json')
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, 'r') as f:
            config = json.load(f)
    else:
        # Fallback if running from a different directory
        config = {}
        print(f"Warning: Config file not found at {CONFIG_PATH}")
except Exception as e:
    print(f"Error loading config: {e}")
    config = {}

API_KEY = config.get('api_key')
BASE_URL = config.get('base_url', 'https://ark.cn-beijing.volces.com/api/v3/')
MODEL = config.get('model')

# Ensure uploads directory exists and clean it on startup
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Clean uploads directory on startup
print(f"Cleaning uploads directory: {UPLOAD_FOLDER}")
for filename in os.listdir(UPLOAD_FOLDER):
    file_path = os.path.join(UPLOAD_FOLDER, filename)
    try:
        if os.path.isfile(file_path):
            os.unlink(file_path)
            print(f"Deleted: {file_path}")
    except Exception as e:
        print(f"Failed to delete {file_path}: {e}")

def call_vision_language_model(image_path=None, description=""):
    """
    调用视觉语言大模型分析图片和描述说明
    Args:
        image_path: 本地图片路径（必填）
        description: 用户描述说明
    Returns:
        包含巡检分析报告的字典
    """
    if not API_KEY or not BASE_URL or not MODEL:
        print("Warning: Missing API configuration for vision language model")
        print(f"API_KEY: {'Set' if API_KEY else 'Not set'}")
        print(f"BASE_URL: {BASE_URL}")
        print(f"MODEL: {MODEL}")
        return None
    
    if not image_path or not os.path.exists(image_path):
        print(f"Error: Image file not found: {image_path}")
        return None
    
    try:
        # 导入OpenAI SDK
        from openai import OpenAI
        
        print(f"Calling vision language model using OpenAI SDK")
        print(f"Model: {MODEL}")
        print(f"Image path: {image_path}")
        print(f"Description: {description}")
        
        # 初始化OpenAI客户端
        client = OpenAI(
            api_key=API_KEY,
            base_url=BASE_URL,
            # 深度思考耗时更长，避免连接超时导致失败，请设置更大的超时限制
            timeout=1800,
        )
        
        # 构建系统提示词
        system_prompt = """你是一个专业的电力巡检分析专家。请根据提供的图片和描述，生成详细的巡检分析报告。

## 核心任务：
1. **准确识别图片中的电力设备及其状态**。
2. **严格区分异物挂载与设备本身损坏**（例如：挂在导线上的风筝或塑料袋是“导线异物悬挂”，而不是“伞裙破损”）。
3. **从小样本示例中学习识别逻辑**。

## 识别逻辑参考（Few-Shot Examples）：
- **示例 1（导线异物）**：图片显示导线上缠绕着彩色塑料袋、风筝、气球或鸟巢。
  - 结果：detected_objects: ["输电导线"], defect_description: "导线异物悬挂（塑料袋、风筝线、鸟巢等）", defect_probability: 0.95, severity: "高", urgency: "立即", affected_components: ["A相导线"], risk_assessment: "可能引发短路、放电故障，影响线路安全运行"
- **示例 2（绝缘子损坏）**：图片显示绝缘子片缺失、裂纹或烧伤痕迹。
  - 结果：detected_objects: ["绝缘子串"], defect_description: "伞裙破损/断裂", defect_probability: 0.9, severity: "高", urgency: "48小时内", affected_components: ["C相绝缘子"], risk_assessment: "存在闪络风险，可能导致线路跳闸"
- **示例 3（导线断股）**：图片显示导线表面有铝股翘起、断裂或散开。
  - 结果：detected_objects: ["输电导线"], defect_description: "导线散股/断股", defect_probability: 0.98, severity: "中", urgency: "计划内", affected_components: ["外层铝绞线"], risk_assessment: "影响导线机械强度，长期可能断裂"
- **示例 4（无关图片）**：图片显示猫、狗、室内装修或纯风景。
  - 结果：detected_objects: ["非电力巡检图片"], defect_description: "非电力巡检图片，无法进行分析", defect_probability: 0.0, severity: "无", urgency: "无", affected_components: [], risk_assessment: "无"

## 报告要求：
1. 检测到的对象 (detected_objects)：从以下优先选项中选择，可以多选：
   - 杆塔主材、连接节点、拉线
   - 输电导线、地线、铝绞线
   - OPGW光缆、通信光缆
   - 绝缘子串、复合绝缘子、均压环
   - 导线跳线、连接金具
   - 树木、植被
   - 违章建筑物、施工机械
   - 其他相关电力设备
   
   如果图片完全不相关，请返回：["非电力巡检图片"]

2. 缺陷概率 (defect_probability)：0-1之间的数值，表示缺陷存在的可能性。

3. 缺陷描述 (defect_description)：从以下优先选项中选择最匹配的：
   - 严重锈蚀（杆塔、拉线、金具）
   - 导线异物悬挂（塑料袋、风筝线、鸟巢等）
   - 导线散股/断股
   - 导线损伤、电弧烧伤
   - 导线松弛、弧垂过大
   - 导线污秽、绝缘子污闪
   - 严重覆冰
   - 伞裙破损/断裂
   - OPGW光缆外层放电烧断
   - 树木与导线距离不足（垂直/水平）
   - 线路旁有违章建筑物
   - 线路跨越居民区对地距离不足
   - 其他电力设备缺陷
   
   如果图片完全不相关，请返回："非电力巡检图片，无法进行分析"

4. 缺陷严重程度 (severity)：根据缺陷对电力系统安全的影响程度判断：
   - 高：可能导致线路跳闸、设备损坏、人身安全事故
   - 中：影响设备寿命或运行效率，存在安全隐患
   - 低：轻微缺陷，不影响短期安全运行
   - 无：非电力巡检图片或无缺陷

5. 处理紧急程度 (urgency)：根据缺陷的紧急程度判断：
   - 立即：需要立即处理，存在重大安全隐患
   - 48小时内：需要在48小时内安排处理
   - 计划内：可在下次定期维护时处理
   - 无：非电力巡检图片或无缺陷

6. 受影响的具体部件 (affected_components)：描述具体受影响的部件，如：
   - A相导线、B相导线、C相导线
   - 上层横担、中层横担、下层横担
   - 左相绝缘子、中相绝缘子、右相绝缘子
   - 具体金具名称
   - 如果无法确定具体部件，请描述大致范围

7. 风险评估 (risk_assessment)：分析该缺陷可能导致的后果，如：
   - 可能引发短路、放电故障
   - 影响线路安全运行
   - 存在闪络风险，可能导致线路跳闸
   - 影响导线机械强度，长期可能断裂
   - 无：非电力巡检图片或无缺陷

8. 处理建议 (recommendation)：根据具体缺陷情况生成具体的、专业、可操作的建议。

## 输出格式：
请以JSON格式返回结果，包含以下字段：detected_objects, defect_probability, defect_description, severity, urgency, affected_components, risk_assessment, recommendation。

## 注意：
- 仔细观察图片细节，特别是细小的异物或导线表面的异常。
- 处理建议要具体，例如“建议使用无人机喷火清除异物”或“建议申请停电更换绝缘子”。
- 如果图片显示多种缺陷，请选择最主要的一种进行描述。"""
        
        # 读取图片并转换为base64
        import base64
        import mimetypes
        
        # 获取图片MIME类型
        mime_type, _ = mimetypes.guess_type(image_path)
        if not mime_type:
            mime_type = "image/jpeg"  # 默认类型
        
        with open(image_path, "rb") as image_file:
            encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
        
        print(f"Using local image: {image_path}, size: {len(encoded_string)} bytes")
        
        # 构建用户消息内容
        user_content = []
        
        # 添加文本描述
        if description:
            user_content.append({
                "type": "text",
                "text": f"用户描述：{description}\n\n请分析这张电力巡检图片："
            })
        else:
            user_content.append({
                "type": "text",
                "text": "请分析这张电力巡检图片："
            })
        
        # 添加图片信息
        user_content.append({
            "type": "image_url",
            "image_url": {
                "url": f"data:{mime_type};base64,{encoded_string}"
            }
        })
        
        print(f"Sending request to vision language model using OpenAI SDK...")
        
        try:
            # 发送请求，禁用深度思考能力
            response = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": user_content
                    }
                ],
                max_tokens=1000,
                temperature=0.1,
                extra_body={
                    "thinking": {
                        "type": "disabled",  # 不使用深度思考能力
                    }
                }
            )
            
            print(f"Response received successfully")
            
            # 解析响应
            content = response.choices[0].message.content
            print(f"Model response content (first 200 chars): {content[:200]}...")
            
            # 解析JSON响应
            try:
                import json as json_module
                parsed_result = json_module.loads(content)
                print(f"Successfully parsed JSON response")
                return parsed_result
            except json_module.JSONDecodeError as e:
                print(f"Failed to parse as JSON: {e}")
                # 尝试从文本中提取JSON部分
                import re
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    try:
                        parsed_result = json_module.loads(json_match.group())
                        print(f"Extracted JSON from response")
                        return parsed_result
                    except:
                        pass
                
                # 如果不是JSON，尝试从文本中提取关键信息
                return {
                    "raw_response": content,
                    "detected_objects": ["待分析对象"],
                    "defect_probability": 0.5,
                    "defect_description": "待分析缺陷",
                    "recommendation": "请根据图片和描述进行详细分析",
                    "location": ""
                }
                
        except Exception as api_error:
            print(f"API call failed: {api_error}")
            import traceback
            print(f"API call traceback: {traceback.format_exc()}")
            return None
             
    except Exception as e:
        print(f"Error calling vision language model using OpenAI SDK: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return None

@app.route('/api/analyze', methods=['POST'])
def analyze_image():
    """
    Endpoint for image analysis.
    Uses vision language model to analyze image and description.
    Extracts location from description if available, otherwise leaves it empty.
    """
    description = ''
    image_path = None
    image_url = None
    
    # 检查文件上传字段，支持'file'和'image'字段名
    file_field_name = None
    if 'file' in request.files:
        file_field_name = 'file'
    elif 'image' in request.files:
        file_field_name = 'image'
    
    if file_field_name:
        file = request.files[file_field_name]
        description = request.form.get('description', '')
        if file.filename != '':
            filename = file.filename
            image_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(image_path)
    else:
        if request.is_json:
            data = request.json
            description = data.get('description', '')
            image_url = data.get('image_url') or data.get('sample_url')
            scenario = data.get('scenario')
        else:
            description = request.form.get('description', '')
            image_url = request.form.get('image_url') or request.form.get('sample_url')
            scenario = request.form.get('scenario')
        
        # 处理测试样例中的 image_url 为本地路径
        if image_url:
            import urllib.parse
            # 解码 URL 编码的字符（如 %E5%BC%82...）
            decoded_url = urllib.parse.unquote(image_url)
            
            # 兼容前端传来的各种路径格式，如 /tests/xxx.jpg 或 tests/xxx.jpg
            if 'tests/' in decoded_url:
                filename = decoded_url.split('tests/')[-1]
                # 移除可能的查询参数
                filename = filename.split('?')[0]
                potential_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'tests', filename)
                if os.path.exists(potential_path):
                    image_path = potential_path
            elif 'uploads/' in decoded_url:
                filename = decoded_url.split('uploads/')[-1]
                filename = filename.split('?')[0]
                potential_path = os.path.join(UPLOAD_FOLDER, filename)
                if os.path.exists(potential_path):
                    image_path = potential_path
    
    # Call vision language model for analysis
    analysis_result = call_vision_language_model(
        image_path=image_path,
        description=description
    )
    
    if analysis_result is None:
        # Fallback to simple analysis if vision model fails
        print("Vision language model failed, using fallback analysis")
        
        # Simple extraction logic for location from description
        extracted_location = ""
        if description:
            import re
            line_match = re.search(r'[A-Za-z0-9\-]+线路', description)
            tower_match = re.search(r'#[0-9]+号塔', description)
            
            parts = []
            if line_match: parts.append(line_match.group())
            if tower_match: parts.append(tower_match.group())
            
            if parts:
                extracted_location = " ".join(parts)
            elif "号塔" in description or "线路" in description:
                # Fallback to a simpler search if regex fails but keywords exist
                extracted_location = description
        
        # Simulate processing time
        time.sleep(1)
        
        # Determine scenario based on description keywords for fallback
        scenario = 'unknown'
        description_lower = description.lower()
        if '锈' in description_lower or 'rust' in description_lower:
            scenario = 'rust'
        elif '异物' in description_lower or 'foreign' in description_lower:
            scenario = 'foreign_object'
        elif '散股' in description_lower or '断股' in description_lower or 'broken' in description_lower or 'strand' in description_lower:
            scenario = 'broken_strand'
        elif '覆冰' in description_lower or 'ice' in description_lower:
            scenario = 'icing'
        elif '绝缘子' in description_lower or 'insulator' in description_lower:
            scenario = 'insulator'
        
        # Fallback hardcoded results (only used when vision model fails)
        base_result = {}
        if scenario == 'rust':
            base_result = {
                "detected_objects": ["杆塔主材", "连接节点"],
                "defect_probability": 0.94,
                "defect_description": "严重锈蚀",
                "severity": "中",
                "urgency": "计划内",
                "affected_components": ["杆塔连接金具"],
                "risk_assessment": "长期腐蚀可能影响结构强度",
                "recommendation": "检测到严重锈蚀，建议在下一次定期维护中进行防腐处理。",
            }
        elif scenario == 'foreign_object':
            base_result = {
                "detected_objects": ["输电导线", "缠绕异物"],
                "defect_probability": 0.98,
                "defect_description": "导线异物悬挂",
                "severity": "高",
                "urgency": "立即",
                "affected_components": ["导线表面"],
                "risk_assessment": "可能引发短路、放电故障",
                "recommendation": "发现导线上有塑料袋/风筝线缠绕，建议使用激光炮或无人机喷火清除。",
            }
        elif scenario == 'broken_strand':
            base_result = {
                "detected_objects": ["输电导线", "铝绞线"],
                "defect_probability": 0.96,
                "defect_description": "导线散股/断股",
                "severity": "中",
                "urgency": "48小时内",
                "affected_components": ["外层铝绞线"],
                "risk_assessment": "影响导线机械强度，长期可能断裂",
                "recommendation": "导线外层铝股断裂，影响机械强度和导电性能，建议尽快安排修补。",
            }
        elif scenario == 'icing':
            base_result = {
                "detected_objects": ["输电导线", "绝缘子串"],
                "defect_probability": 0.92,
                "defect_description": "严重覆冰",
                "severity": "高",
                "urgency": "立即",
                "affected_components": ["导线及绝缘子"],
                "risk_assessment": "可能引发导线舞动、断线事故",
                "recommendation": "线路覆冰厚度超过警戒值，建议启动直流融冰装置或机械除冰。",
            }
        elif scenario == 'insulator':
            base_result = {
                "detected_objects": ["复合绝缘子", "均压环"],
                "defect_probability": 0.99,
                "defect_description": "伞裙破损 / 断裂",
                "severity": "高",
                "urgency": "48小时内",
                "affected_components": ["绝缘子伞裙"],
                "risk_assessment": "存在闪络风险，可能导致线路跳闸",
                "recommendation": "绝缘子伞裙破损严重，存在闪络风险，建议48小时内更换。",
            }
        else:
            base_result = {
                "detected_objects": ["电力设备"],
                "defect_probability": 0.0,
                "defect_description": "无法识别缺陷 (模型调用失败且无描述)",
                "severity": "无",
                "urgency": "无",
                "affected_components": [],
                "risk_assessment": "无",
                "recommendation": "请尝试重新上传更清晰的照片，或在描述中补充相关情况。",
            }
        
        if description:
            base_result['user_note'] = description
        
        if image_path:
            base_result['image_path'] = image_path
            
        return jsonify({
            "status": "success",
            "result": base_result,
            "source": "fallback"
        })
    
    # Vision model succeeded
    # Ensure the result has required fields
    if 'detected_objects' not in analysis_result:
        analysis_result['detected_objects'] = ["待分析对象"]
    if 'defect_probability' not in analysis_result:
        analysis_result['defect_probability'] = 0.5
    if 'defect_description' not in analysis_result:
        analysis_result['defect_description'] = "待分析缺陷"
    if 'severity' not in analysis_result:
        analysis_result['severity'] = "待评估"
    if 'urgency' not in analysis_result:
        analysis_result['urgency'] = "待评估"
    if 'affected_components' not in analysis_result:
        analysis_result['affected_components'] = ["待识别部件"]
    if 'risk_assessment' not in analysis_result:
        analysis_result['risk_assessment'] = "待评估风险"
    if 'recommendation' not in analysis_result:
        analysis_result['recommendation'] = "请根据图片和描述进行详细分析"
    
    if description and 'user_note' not in analysis_result:
        analysis_result['user_note'] = description
    
    if image_path:
        analysis_result['image_path'] = image_path
        
    return jsonify({
        "status": "success",
        "result": analysis_result,
        "source": "vision_language_model"
    })

@app.route('/api/chat/completions', methods=['POST'])
def chat_completions():
    data = request.json
    user_message = data.get('message', '')
    context = data.get('context', {})
    
    image_path = context.get('image_path', None)
    
    if not API_KEY or not BASE_URL or not MODEL:
        return jsonify({
            "status": "success",
            "reply": "抱歉，模型配置缺失，请检查后端配置。"
        })
    
    try:
        from openai import OpenAI
        
        client = OpenAI(
            api_key=API_KEY,
            base_url=BASE_URL,
            # 深度思考耗时更长，避免连接超时导致失败，请设置更大的超时限制
            timeout=1800,
        )
        
        system_prompt = """你是一个专业的电力巡检智能助手。用户已经上传了电力巡检图片并完成了分析报告，现在需要基于图片和报告内容进行对话。

请根据用户的问题，结合巡检分析报告的内容，提供专业、详细的回答。如果用户询问的内容需要参考图片细节，请根据你的视觉理解进行回答。

回答要专业、实用、易于理解，使用中文回复。"""
        
        user_content = []
        
        report_text = f"""
巡检分析报告：
- 检测对象：{', '.join(context.get('detected_objects', []))}
- 缺陷描述：{context.get('defect_description', '')}
- 缺陷概率：{context.get('defect_probability', 0) * 100:.1f}%
- 严重程度：{context.get('severity', '')}
- 处理紧急程度：{context.get('urgency', '')}
- 受影响部件：{', '.join(context.get('affected_components', []))}
- 风险评估：{context.get('risk_assessment', '')}
- 处理建议：{context.get('recommendation', '')}
"""
        
        user_content.append({
            "type": "text",
            "text": f"以下是巡检分析报告：\n{report_text}\n\n用户问题：{user_message}"
        })
        
        if image_path and os.path.exists(image_path):
            import base64
            import mimetypes
            mime_type, _ = mimetypes.guess_type(image_path)
            if not mime_type:
                mime_type = "image/jpeg"
            
            with open(image_path, "rb") as image_file:
                encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
            
            user_content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:{mime_type};base64,{encoded_string}"
                }
            })
        
        def generate():
            try:
                response = client.chat.completions.create(
                    model=MODEL,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content}
                    ],
                    max_tokens=1000,
                    temperature=0.7,
                    stream=True,
                    extra_body={
                        "thinking": {
                            "type": "disabled",  # 不使用深度思考能力
                        }
                    }
                )
                
                for chunk in response:
                    if chunk.choices[0].delta.content:
                        yield f"data: {json.dumps({'content': chunk.choices[0].delta.content})}\n\n"
                
                yield "data: [DONE]\n\n"
                
            except Exception as e:
                print(f"Stream generation failed: {e}")
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
                yield "data: [DONE]\n\n"
        
        return app.response_class(generate(), mimetype='text/event-stream', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})
        
    except Exception as e:
        print(f"Chat completion failed: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return jsonify({
            "status": "success",
            "reply": f"抱歉，对话请求失败：{str(e)}"
        })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
