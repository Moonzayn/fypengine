/**
 * Main Application
 * Handles all dashboard functionality
 */

// Global state
const AppState = {
    currentSection: 'dashboard',
    autoPostRunning: false,
    uploadedVideoPath: null,
    wsConnection: null
};

// ============================================
// Initialization
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initDashboard();
    initEventListeners();
    initWebSocket();
    loadInitialData();
});

// ============================================
// Navigation
// ============================================

function initNavigation() {
    // Sidebar navigation
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const section = item.dataset.section;
            navigateToSection(section);
        });
    });
}

function navigateToSection(section) {
    // Update nav
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.toggle('active', item.dataset.section === section);
    });
    
    // Update content
    document.querySelectorAll('.content-section').forEach(sec => {
        sec.classList.toggle('active', sec.id === section);
    });
    
    AppState.currentSection = section;
    
    // Load section-specific data
    loadSectionData(section);
}

function loadSectionData(section) {
    switch(section) {
        case 'dashboard':
            loadDashboardData();
            break;
        case 'scheduler':
            loadSchedule();
            break;
        case 'data':
            loadDataStats();
            break;
    }
}

// ============================================
// Dashboard
// ============================================

async function initDashboard() {
    document.getElementById('refresh-btn').addEventListener('click', loadDashboardData);
    document.getElementById('generate-briefing').addEventListener('click', generateBriefing);
}

async function loadDashboardData() {
    try {
        const stats = await API.getSystemStats();
        
        // Update counts
        document.getElementById('trending-count').textContent = 
            stats.data_stats?.trending?.count || 0;
        document.getElementById('hashtag-count').textContent = 
            stats.data_stats?.hashtags?.count || 0;
        document.getElementById('sound-count').textContent = 
            stats.data_stats?.sounds?.count || 0;
        
        const schedule = await API.getSchedule();
        document.getElementById('scheduled-count').textContent = 
            schedule.summary?.pending || 0;
            
    } catch (error) {
        console.error('Error loading dashboard:', error);
        Toast.error('Failed to load dashboard data');
    }
}

async function generateBriefing() {
    try {
        Loading.show('briefing-content');
        
        await API.runAnalysis('briefing');
        
        // Wait a bit for processing
        setTimeout(async () => {
            const briefing = await API.getAnalysisResults('briefing');
            displayBriefing(briefing);
        }, 3000);
        
    } catch (error) {
        console.error('Error generating briefing:', error);
        Toast.error('Failed to generate briefing');
        Loading.hide('briefing-content');
    }
}

function displayBriefing(briefing) {
    const content = document.getElementById('briefing-content');
    
    let html = `
        <div class="briefing">
            <p class="briefing-date">📅 ${new Date(briefing.date).toLocaleDateString()}</p>
            <p class="briefing-summary">${briefing.summary}</p>
            
            <h3>🎯 Top Opportunities</h3>
            <ul class="opportunity-list">
    `;
    
    briefing.top_opportunities?.forEach(opp => {
        html += `
            <li>
                <strong>${opp.opportunity}</strong>
                <p>${opp.why}</p>
                <small>Action: ${opp.action}</small>
            </li>
        `;
    });
    
    html += `
            </ul>
            
            <h3>📋 Recommended Actions</h3>
            <ul class="action-list">
    `;
    
    briefing.recommended_actions?.forEach(action => {
        html += `<li>${action.action} - ${action.reason}</li>`;
    });
    
    html += `</ul></div>`;
    
    content.innerHTML = html;
}

// ============================================
// Quick Actions
// ============================================

async function quickAction(action) {
    switch(action) {
        case 'scrape-all':
            await startScraping('all', 50);
            break;
        case 'analyze-all':
            await runAnalysis('all');
            break;
        case 'generate-ideas':
            await generateContent('ideas');
            break;
        case 'start-autopost':
            await toggleAutoPost();
            break;
    }
}

// ============================================
// Scraping
// ============================================

document.getElementById('start-scraping')?.addEventListener('click', async () => {
    const target = document.getElementById('scrape-target').value;
    const maxItems = parseInt(document.getElementById('scrape-max').value);
    await startScraping(target, maxItems);
});

async function startScraping(target, maxItems) {
    try {
        Toast.info('Starting scraping...');
        
        const result = await API.startScraping(target, maxItems);
        
        Toast.success('Scraping started! Check status in a few moments.');
        
        // Check status after delay
        setTimeout(async () => {
            const status = await API.getScrapingStatus();
            displayScrapingStatus(status);
        }, 5000);
        
    } catch (error) {
        console.error('Scraping error:', error);
        Toast.error('Failed to start scraping');
    }
}

function displayScrapingStatus(status) {
    const element = document.getElementById('scraping-status');
    
    let html = '<div class="status-grid">';
    
    for (const [type, info] of Object.entries(status)) {
        html += `
            <div class="status-item">
                <strong>${type}:</strong>
                <span>${info.count} items</span>
                <small>${formatDate(info.last_scraped)}</small>
            </div>
        `;
    }
    
    html += '</div>';
    element.innerHTML = html;
}

// ============================================
// Analysis
// ============================================

// Tab switching
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        const tab = btn.dataset.tab;
        
        // Update buttons
        document.querySelectorAll('.tab-btn').forEach(b => {
            b.classList.toggle('active', b.dataset.tab === tab);
        });
        
        // Update panels
        document.querySelectorAll('.tab-panel').forEach(panel => {
            panel.classList.toggle('active', panel.id === `${tab}-tab`);
        });
    });
});

async function runAnalysis(type) {
    try {
        Toast.info(`Running ${type} analysis...`);
        
        await API.runAnalysis(type);
        
        // Wait for processing
        setTimeout(async () => {
            const results = await API.getAnalysisResults(type);
            displayAnalysisResults(type, results);
            Toast.success('Analysis complete!');
        }, 3000);
        
    } catch (error) {
        console.error('Analysis error:', error);
        Toast.error('Analysis failed');
    }
}

function displayAnalysisResults(type, results) {
    const element = document.getElementById(`${type}-results`);
    
    // Format results based on type
    let html = '';
    
    switch(type) {
        case 'virality':
            html = formatViralityResults(results);
            break;
        case 'timing':
            html = formatTimingResults(results);
            break;
        case 'niche':
            html = formatNicheResults(results);
            break;
        case 'competitor':
            html = formatCompetitorResults(results);
            break;
    }
    
    element.innerHTML = html;
}

function formatViralityResults(data) {
    return `
        <div class="analysis-results">
            <div class="metric">
                <label>Average Virality Score:</label>
                <span class="value">${data.video_analysis?.average_score || 0}</span>
            </div>
            <div class="metric">
                <label>High Potential Content:</label>
                <span class="value">${data.video_analysis?.high_potential_count || 0}</span>
            </div>
        </div>
    `;
}

function formatTimingResults(data) {
    let html = '<div class="timing-results"><h4>Best Posting Times:</h4><ul>';
    
    data.optimal_times?.overall_best?.forEach(time => {
        html += `<li>${time.time} (${time.day}) - Score: ${time.score}</li>`;
    });
    
    html += '</ul></div>';
    return html;
}

function formatNicheResults(data) {
    let html = '<div class="niche-results"><h4>Niche Opportunities:</h4><ul>';
    
    data.niche_opportunities?.forEach(opp => {
        html += `<li><strong>${opp.niche}</strong> - Score: ${opp.opportunity_score}</li>`;
    });
    
    html += '</ul></div>';
    return html;
}

function formatCompetitorResults(data) {
    return `
        <div class="competitor-results">
            <p>Competitors Analyzed: ${data.competitor_count || 0}</p>
            <p>Average Engagement: ${data.performance_summary?.avg_engagement_rate || 0}%</p>
        </div>
    `;
}

// ============================================
// Generation
// ============================================

async function generateContent(type) {
    try {
        const count = parseInt(document.getElementById(`${type}-count`)?.value || 10);
        
        Toast.info(`Generating ${count} ${type}...`);
        
        await API.generateContent(type, count);
        
        // Wait for generation
        setTimeout(async () => {
            const results = await API.getGenerationResults(type);
            displayGeneratedContent(results);
            Toast.success(`Generated ${count} ${type}!`);
        }, 5000);
        
    } catch (error) {
        console.error('Generation error:', error);
        Toast.error('Generation failed');
    }
}

function displayGeneratedContent(results) {
    const element = document.getElementById('generation-results');
    
    if (!results.items || results.items.length === 0) {
        element.innerHTML = '<p>No content generated</p>';
        return;
    }
    
    let html = '<div class="generated-items">';
    
    results.items.forEach((item, index) => {
        html += `
            <div class="generated-item">
                <h4>#${index + 1}: ${item.title || item.text || 'Generated Item'}</h4>
                <button onclick="copyToClipboard('${JSON.stringify(item).replace(/'/g, "\\'")}')">
                    Copy
                </button>
            </div>
        `;
    });
    
    html += '</div>';
    element.innerHTML = html;
}

// ============================================
// Repurpose
// ============================================

const uploadArea = document.getElementById('upload-area');
const videoInput = document.getElementById('video-upload');

uploadArea?.addEventListener('click', () => videoInput.click());

uploadArea?.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.classList.add('dragover');
});

uploadArea?.addEventListener('dragleave', () => {
    uploadArea.classList.remove('dragover');
});

uploadArea?.addEventListener('drop', async (e) => {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        await handleVideoUpload(files[0]);
    }
});

videoInput?.addEventListener('change', async (e) => {
    if (e.target.files.length > 0) {
        await handleVideoUpload(e.target.files[0]);
    }
});

async function handleVideoUpload(file) {
    if (!file.type.startsWith('video/')) {
        Toast.error('Please select a video file');
        return;
    }
    
    try {
        Toast.info('Uploading video...');
        
        const result = await API.uploadVideo(file);
        
        AppState.uploadedVideoPath = result.path;
        
        document.getElementById('upload-status').innerHTML = `
            <div class="upload-success">
                ✓ ${result.filename} (${result.size_mb.toFixed(2)} MB)
            </div>
        `;
        
        document.getElementById('process-video').disabled = false;
        
        Toast.success('Video uploaded successfully!');
        
    } catch (error) {
        console.error('Upload error:', error);
        Toast.error('Upload failed');
    }
}

document.getElementById('process-video')?.addEventListener('click', async () => {
    if (!AppState.uploadedVideoPath) {
        Toast.error('Please upload a video first');
        return;
    }
    
    try {
        Toast.info('Processing video...');
        
        const operations = [];
        if (document.getElementById('crop-video').checked) operations.push('crop');
        if (document.getElementById('add-subtitles').checked) operations.push('subtitle');
        if (document.getElementById('export-formats').checked) operations.push('export');
        
        for (const op of operations) {
            await API.processVideo(AppState.uploadedVideoPath, op);
        }
        
        Toast.success('Video processing started!');
        
        // Load processed videos after delay
        setTimeout(loadProcessedVideos, 10000);
        
    } catch (error) {
        console.error('Processing error:', error);
        Toast.error('Processing failed');
    }
});

async function loadProcessedVideos() {
    try {
        const result = await API.getProcessedVideos();
        
        const element = document.getElementById('processed-videos');
        
        let html = '<div class="video-list">';
        
        result.videos?.forEach(video => {
            html += `
                <div class="video-item">
                    <strong>${video.name}</strong>
                    <small>${(video.size_kb / 1024).toFixed(2)} MB</small>
                    <button onclick="downloadVideo('${video.name}')">Download</button>
                </div>
            `;
        });
        
        html += '</div>';
        element.innerHTML = html;
        
    } catch (error) {
        console.error('Error loading videos:', error);
    }
}

// ============================================
// Scheduler
// ============================================

document.getElementById('add-schedule')?.addEventListener('click', async () => {
    const data = {
        file_path: document.getElementById('schedule-file').value,
        datetime: document.getElementById('schedule-datetime').value,
        platform: document.getElementById('schedule-platform').value,
        caption: document.getElementById('schedule-caption').value,
        hashtags: []
    };
    
    try {
        await API.addScheduledPost(data);
        Toast.success('Post scheduled!');
        loadSchedule();
    } catch (error) {
        Toast.error('Failed to schedule post');
    }
});

async function loadSchedule() {
    try {
        const schedule = await API.getSchedule();
        displaySchedule(schedule);
    } catch (error) {
        console.error('Error loading schedule:', error);
    }
}

function displaySchedule(schedule) {
    const element = document.getElementById('scheduled-posts');
    
    if (!schedule.posts || schedule.posts.length === 0) {
        element.innerHTML = '<p class="text-muted">No scheduled posts</p>';
        return;
    }
    
    let html = '<div class="schedule-list">';
    
    schedule.posts.forEach(post => {
        html += `
            <div class="schedule-item">
                <div class="schedule-time">${new Date(post.datetime).toLocaleString()}</div>
                <div class="schedule-platform">${post.platform}</div>
                <div class="schedule-status">${post.status}</div>
                <button onclick="removePost('${post.id}')">Remove</button>
            </div>
        `;
    });
    
    html += '</div>';
    element.innerHTML = html;
}

async function removePost(postId) {
    try {
        await API.removeScheduledPost(postId);
        Toast.success('Post removed');
        loadSchedule();
    } catch (error) {
        Toast.error('Failed to remove post');
    }
}

// Auto-post control
document.getElementById('start-autopost')?.addEventListener('click', () => toggleAutoPost(true));
document.getElementById('stop-autopost')?.addEventListener('click', () => toggleAutoPost(false));

async function toggleAutoPost(start = true) {
    try {
        if (start) {
            await API.controlAutoPost('start');
            AppState.autoPostRunning = true;
            document.getElementById('start-autopost').style.display = 'none';
            document.getElementById('stop-autopost').style.display = 'inline-flex';
            Toast.success('Auto-post started');
        } else {
            await API.controlAutoPost('stop');
            AppState.autoPostRunning = false;
            document.getElementById('start-autopost').style.display = 'inline-flex';
            document.getElementById('stop-autopost').style.display = 'none';
            Toast.info('Auto-post stopped');
        }
    } catch (error) {
        Toast.error('Failed to control auto-post');
    }
}

// ============================================
// Data Management
// ============================================

async function loadDataStats() {
    try {
        const stats = await API.getSystemStats();
        
        // Update badges
        document.getElementById('trending-badge').textContent = 
            `${stats.data_stats?.trending?.count || 0} items`;
        document.getElementById('hashtag-badge').textContent = 
            `${stats.data_stats?.hashtags?.count || 0} items`;
        document.getElementById('sound-badge').textContent = 
            `${stats.data_stats?.sounds?.count || 0} items`;
        document.getElementById('competitor-badge').textContent = 
            `${stats.data_stats?.competitors?.count || 0} items`;
        
        // Display system stats
        const element = document.getElementById('system-stats');
        element.innerHTML = `
            <div class="stats">
                <p>Total Storage: ${stats.total_storage_mb?.toFixed(2) || 0} MB</p>
                <p>Scripts: ${stats.output_stats?.scripts || 0}</p>
                <p>Captions: ${stats.output_stats?.captions || 0}</p>
                <p>Ideas: ${stats.output_stats?.ideas || 0}</p>
                <p>Rendered Videos: ${stats.output_stats?.rendered || 0}</p>
            </div>
        `;
        
    } catch (error) {
        console.error('Error loading data stats:', error);
    }
}

async function viewData(type) {
    try {
        let data;
        
        switch(type) {
            case 'trending':
                data = await API.getTrendingData();
                break;
            case 'hashtags':
                data = await API.getHashtagData();
                break;
            case 'sounds':
                data = await API.getSoundData();
                break;
            case 'competitors':
                data = await API.getCompetitorData();
                break;
        }
        
        Modal.show(`${type} Data`, `<pre>${JSON.stringify(data, null, 2)}</pre>`);
        
    } catch (error) {
        Toast.error('Failed to load data');
    }
}

async function downloadData(type) {
    const data = await API[`get${type.charAt(0).toUpperCase() + type.slice(1)}Data`]();
    downloadJSON(data, `${type}_${Date.now()}.json`);
}

async function clearData(type) {
    if (confirm(`Clear all ${type} data?`)) {
        try {
            await API.clearData(type);
            Toast.success('Data cleared');
            loadDataStats();
        } catch (error) {
            Toast.error('Failed to clear data');
        }
    }
}

// ============================================
// WebSocket
// ============================================

function initWebSocket() {
    const ws = new WebSocket(`ws://${window.location.host}/ws`);
    
    ws.onopen = () => {
        console.log('WebSocket connected');
        AppState.wsConnection = ws;
    };
    
    ws.onmessage = (event) => {
        const message = JSON.parse(event.data);
        handleWebSocketMessage(message);
    };
    
    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
    };
    
    ws.onclose = () => {
        console.log('WebSocket disconnected');
        // Reconnect after delay
        setTimeout(initWebSocket, 5000);
    };
}

function handleWebSocketMessage(message) {
    console.log('WebSocket message:', message);
    
    // Handle real-time updates
    switch(message.type) {
        case 'scraping_complete':
            Toast.success('Scraping complete!');
            loadDashboardData();
            break;
        case 'analysis_complete':
            Toast.success('Analysis complete!');
            break;
        case 'generation_complete':
            Toast.success('Generation complete!');
            break;
        case 'post_published':
            Toast.success('Post published successfully!');
            loadSchedule();
            break;
    }
}

// ============================================
// Event Listeners
// ============================================

function initEventListeners() {
    // Modal close
    window.closeModal = () => Modal.close();
    
    // Click outside modal to close
    document.getElementById('modal')?.addEventListener('click', (e) => {
        if (e.target.id === 'modal') {
            Modal.close();
        }
    });
}

// ============================================
// Initial Data Load
// ============================================

async function loadInitialData() {
    await loadDashboardData();
}

// ============================================
// Export Functions for Global Access
// ============================================

window.quickAction = quickAction;
window.runAnalysis = runAnalysis;
window.generateContent = generateContent;
window.viewData = viewData;
window.downloadData = downloadData;
window.clearData = clearData;
window.removePost = removePost;
window.copyToClipboard = copyToClipboard;
window.closeModal = Modal.close;