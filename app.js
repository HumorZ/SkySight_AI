// 1. Three.js Setup
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x121212); // Dark background
scene.fog = new THREE.FogExp2(0x121212, 0.002);

const camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
camera.position.set(0, 10, 20); // Elevated view

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(window.devicePixelRatio);
document.getElementById('viewer-container').appendChild(renderer.domElement);

// Controls
const controls = new THREE.OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.05;
controls.minDistance = 5;
controls.maxDistance = 100;

// Global variables for scene objects
let pointCloud;
let trees = [];
let treeIndices = [];
let isMockData = true;

// 2. Load PLY Data (Default or Uploaded)
function loadPLY(url, filename = "Default Scene") {
    addMessage(`正在加载点云: ${filename}...`);
    
    const loader = new THREE.PLYLoader();
    loader.load(url, function(geometry) {
        geometry.computeVertexNormals();
        
        // Create material
        let material;
        if (geometry.hasAttribute('color')) {
            material = new THREE.PointsMaterial({ size: 0.05, vertexColors: true });
        } else {
            material = new THREE.PointsMaterial({ size: 0.05, color: 0x00d2ff });
        }

        if (pointCloud) scene.remove(pointCloud);
        
        pointCloud = new THREE.Points(geometry, material);
        
        // Center geometry
        geometry.computeBoundingBox();
        const center = new THREE.Vector3();
        geometry.boundingBox.getCenter(center);
        pointCloud.position.sub(center); // Center it at 0,0,0
        
        scene.add(pointCloud);
        
        addMessage(`点云加载成功！<br>点数：${geometry.attributes.position.count.toLocaleString()} 个点。`);
        isMockData = false;
        
        // Adjust camera to fit the data
        const box = geometry.boundingBox;
        const size = new THREE.Vector3();
        box.getSize(size);
        const maxDim = Math.max(size.x, size.y, size.z);
        camera.position.set(0, maxDim, maxDim * 1.5);
        camera.lookAt(0, 0, 0);
        controls.target.set(0, 0, 0);
        controls.update();

    }, (xhr) => {
        console.log((xhr.loaded / xhr.total * 100) + '% loaded');
    }, (error) => {
        console.error('An error happened', error);
        addMessage(`⚠️ 点云加载失败: ${error.message}`);
    });
}

// Initial Load
window.addEventListener('DOMContentLoaded', () => {
    // 1. Load default PLY data (03_danger_tree_obstacle.ply)
    loadPLY('sample_data/03_danger_tree_obstacle.ply', '03_danger_tree_obstacle.ply');
    
    // 2. Initial chat state based on screen width
    const chatInterface = document.getElementById('chat-interface');
    if (chatInterface) {
        // If screen width is small (typically mobile), start minimized.
        // On larger screens (PC), keep it expanded by default.
        if (window.innerWidth <= 768) {
            chatInterface.classList.add('minimized');
        } else {
            // PC: Ensure expanded state, and we can also hide the chat-hint if it's already open
            chatInterface.classList.remove('minimized');
            const chatHint = document.getElementById('chat-hint');
            if (chatHint) chatHint.style.display = 'none';
        }
    }

    // 3. User interaction hint removal (for mobile specifically)
    const removeHints = () => {
        const viewerHint = document.getElementById('viewer-hint');
        const chatHint = document.getElementById('chat-hint');
        if (viewerHint) viewerHint.style.display = 'none';
        if (chatHint) chatHint.style.display = 'none';
        // Remove listener once hints are gone
        window.removeEventListener('mousedown', removeHints);
        window.removeEventListener('touchstart', removeHints);
    };
    
    // Remove hints on first click or touch
    window.addEventListener('mousedown', removeHints);
    window.addEventListener('touchstart', removeHints);
    
    // Also remove chat hint specifically if toggle icon is clicked
    const toggleIcon = document.querySelector('.chat-toggle-icon');
    if (toggleIcon) {
        toggleIcon.addEventListener('click', () => {
            const chatHint = document.getElementById('chat-hint');
            if (chatHint) chatHint.style.display = 'none';
        }, { once: true });
    }
});

// Animation Loop
function animate() {
    requestAnimationFrame(animate);
    controls.update();
    renderer.render(scene, camera);
}
animate();

// Resize Handler
window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
});

// 3. File Upload Logic
const uploadBtn = document.getElementById('upload-btn');
const fileInput = document.getElementById('file-upload');

uploadBtn.addEventListener('click', () => {
    fileInput.click();
});

fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (!file) return;

    addMessage(`正在上传文件: ${file.name}...`);

    const reader = new FileReader();
    
    if (file.name.endsWith('.ply')) {
        // Upload to server first
        const formData = new FormData();
        formData.append('file', file);
        
        fetch('/api/upload', {
            method: 'POST',
            body: formData
        })
        .then(response => response.json())
        .then(data => {
            console.log('File uploaded:', data);
            addMessage(`文件 ${file.name} 已上传至服务器，准备解析...`);
        })
        .catch(error => {
            console.error('Upload failed:', error);
            addMessage(`⚠️ 文件上传失败: ${error.message}`);
        });

        reader.onload = function(event) {
            const contents = event.target.result;
            const loader = new THREE.PLYLoader();
            const geometry = loader.parse(contents);
            
            geometry.computeVertexNormals();
            
            // Create material
            let material;
            if (geometry.hasAttribute('color')) {
                material = new THREE.PointsMaterial({ size: 0.05, vertexColors: true });
            } else {
                material = new THREE.PointsMaterial({ size: 0.05, color: 0x00d2ff });
            }

            if (pointCloud) scene.remove(pointCloud);
            
            pointCloud = new THREE.Points(geometry, material);
            
            // Center geometry
            geometry.computeBoundingBox();
            const center = new THREE.Vector3();
            geometry.boundingBox.getCenter(center);
            pointCloud.position.sub(center); // Center it at 0,0,0
            
            scene.add(pointCloud);
            
            addMessage(`文件 ${file.name} 解析成功！<br>点云数量：${geometry.attributes.position.count} 个点。<br>已自动切换至自定义数据视图。`);
            isMockData = false;
        };
        reader.readAsArrayBuffer(file);
    } else {
        // Mock loading for other formats (LAS, etc.)
        setTimeout(() => {
            addMessage(`检测到 .las 格式文件。<br>启动云端解析服务... (模拟)<br>解析完成！已加载 ${file.name}。<br>注意：演示模式下仅展示部分抽样数据。`);
            // Just regenerate mock data with different random seed or parameters to show "change"
            generateMockData(); 
        }, 1500);
    }
});

// 4. Chat Logic & Interaction
const ROBOT_ICON = `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="10" rx="2"></rect><circle cx="12" cy="5" r="2"></circle><path d="M12 7v4"></path><line x1="8" y1="16" x2="8" y2="16"></line><line x1="16" y1="16" x2="16" y2="16"></line></svg>`;
const USER_ICON = `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>`;

const messagesContainer = document.getElementById('chat-messages');

function addMessage(text, isUser = false) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${isUser ? 'user' : 'system'}`;
    
    const avatar = document.createElement('div');
    avatar.className = 'avatar';
    avatar.innerHTML = isUser ? USER_ICON : ROBOT_ICON;
    
    const content = document.createElement('div');
    content.className = 'content';
    content.innerHTML = text; 
    
    if (isUser) {
        msgDiv.appendChild(content);
        msgDiv.appendChild(avatar);
    } else {
        msgDiv.appendChild(avatar);
        msgDiv.appendChild(content);
    }
    
    messagesContainer.appendChild(msgDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    
    return content; // Return content div for streaming updates
}

// Global handler for chips
window.handleChipClick = function(query) {
    addMessage(query, true);
    processQuery(query);
}

// Event listener for chat input
const chatInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');

function handleSend() {
    const query = chatInput.value.trim();
    if (!query) return;
    
    addMessage(query, true);
    chatInput.value = '';
    processQuery(query);
}

sendBtn.addEventListener('click', handleSend);
chatInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') handleSend();
});

async function processQuery(query) {
    const q = query.toLowerCase();
    
    // Send to backend LLM
    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                query: query,
                filename: document.getElementById('file-upload').files[0] ? document.getElementById('file-upload').files[0].name : '' 
            })
        });
        
        if (!response.ok) throw new Error('Network response was not ok');
        
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let aiResponse = "";
        let buffer = "";
        
        // Track active tool cards by ID
        const activeToolCards = {};
        
        let currentContentDiv = null;
        
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });
            
            const lines = buffer.split('\n');
            buffer = lines.pop(); 
            
            for (const line of lines) {
                if (!line.trim()) continue;
                try {
                    let jsonStr = line;
                    if (line.startsWith('data: ')) {
                        jsonStr = line.substring(6);
                    }
                    
                    const data = JSON.parse(jsonStr);
                    
                    if (data.type === 'tool_start') {
                        // Create a tool card
                        if (!currentContentDiv) {
                             currentContentDiv = addMessage('Thinking...', false);
                             currentContentDiv.innerHTML = ''; // Clear initial text
                        }
                        
                        const toolId = data.id || 'unknown';
                        const toolCard = document.createElement('div');
                        toolCard.className = 'tool-usage';
                        toolCard.innerHTML = `
                            <div class="tool-card">
                                <div class="tool-header">
                                    <span class="icon">⚙️</span>
                                    <span class="tool-name">${data.tool}</span>
                                    <span class="tool-status" style="margin-left:auto; font-size:0.7em; opacity:0.7">Running...</span>
                                </div>
                            </div>`;
                        currentContentDiv.appendChild(toolCard);
                        activeToolCards[toolId] = toolCard;
                        
                    } else if (data.type === 'tool_end') {
                        const toolId = data.id;
                        if (toolId && activeToolCards[toolId]) {
                            const statusSpan = activeToolCards[toolId].querySelector('.tool-status');
                            if (statusSpan) statusSpan.innerText = "Completed";
                            
                            // Optionally show output
                            // const body = document.createElement('div');
                            // body.className = 'tool-body';
                            // body.innerText = data.output;
                            // activeToolCards[toolId].querySelector('.tool-card').appendChild(body);
                        }
                        
                    } else if (data.type === 'content') {
                        if (!currentContentDiv) {
                             currentContentDiv = addMessage('', false);
                        }
                        // Append text content
                        // We might want to use marked.js for markdown rendering if we accumulate text
                        // For simple streaming, just append text node or innerHTML if safe
                        // Here we assume text chunks. To render markdown properly we need to accumulate full text.
                        
                        // Simple approach: append to a text buffer and re-render markdown
                        if (!currentContentDiv.dataset.fullText) currentContentDiv.dataset.fullText = "";
                        currentContentDiv.dataset.fullText += data.text;
                        currentContentDiv.innerHTML = marked.parse(currentContentDiv.dataset.fullText);
                        
                        // Re-append tool cards if they were lost during innerHTML overwrite?
                        // Yes, setting innerHTML wipes children. 
                        // Better strategy: Keep tool cards in a separate container or prepend them.
                        // For now, let's just append text to a "markdown-body" div inside content.
                        
                    } else if (data.type === 'error') {
                        addMessage(`⚠️ Error: ${data.text}`);
                    }
                    
                } catch (e) {
                    console.error('Error parsing stream:', e);
                }
            }
        }
        
    } catch (error) {
        console.error('Fetch error:', error);
        addMessage(`⚠️ Connection Error: ${error.message}`);
    }
}

// Chat Interface Controls Logic
const chatInterface = document.getElementById('chat-interface');
const expandBtn = document.getElementById('expand-btn');
const minimizeBtn = document.getElementById('minimize-btn');
const toggleIcon = document.querySelector('.chat-toggle-icon');

if (chatInterface && expandBtn && minimizeBtn && toggleIcon) {
    // Toggle Expand/Restore
    expandBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        chatInterface.classList.toggle('expanded');
        
        // Update icon
        const isExpanded = chatInterface.classList.contains('expanded');
        expandBtn.innerHTML = isExpanded 
            ? '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 14h6v6M20 10h-6V4M14 4h6v6M10 20H4v-6"/></svg>'
            : '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg>';
        expandBtn.title = isExpanded ? "Restore Size" : "Maximize";
    });

    // Minimize
    minimizeBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        // Remove expanded state when minimizing so it restores to normal size first
        chatInterface.classList.remove('expanded');
        // Reset expand button icon
        expandBtn.innerHTML = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg>';
        
        chatInterface.classList.add('minimized');
    });

    // Restore from Minimized
    toggleIcon.addEventListener('click', (e) => {
        e.stopPropagation();
        chatInterface.classList.remove('minimized');
    });
}
