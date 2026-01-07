/**
 * API Client
 * Handles all API communication with backend
 */

const API = {
    baseURL: '/api',
    
    // Helper method for fetch with error handling
    async request(endpoint, options = {}) {
        try {
            const response = await fetch(`${this.baseURL}${endpoint}`, {
                ...options,
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                }
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    },
    
    // GET request
    async get(endpoint) {
        return this.request(endpoint);
    },
    
    // POST request
    async post(endpoint, data) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    },
    
    // DELETE request
    async delete(endpoint) {
        return this.request(endpoint, {
            method: 'DELETE'
        });
    },
    
    // Upload file
    async upload(endpoint, file) {
        const formData = new FormData();
        formData.append('file', file);
        
        const response = await fetch(`${this.baseURL}${endpoint}`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`Upload failed: ${response.status}`);
        }
        
        return await response.json();
    },
    
    // ========================================
    // Scraping Endpoints
    // ========================================
    
    async startScraping(target, maxItems) {
        return this.post('/scraping/start', { target, max_items: maxItems });
    },
    
    async getScrapingStatus() {
        return this.get('/scraping/status');
    },
    
    // ========================================
    // Analysis Endpoints
    // ========================================
    
    async runAnalysis(type) {
        return this.post('/analysis/run', { analysis_type: type });
    },
    
    async getAnalysisResults(type) {
        return this.get(`/analysis/results/${type}`);
    },
    
    // ========================================
    // Generation Endpoints
    // ========================================
    
    async generateContent(type, count) {
        return this.post('/generation/generate', {
            generation_type: type,
            count: count
        });
    },
    
    async getGenerationResults(type) {
        return this.get(`/generation/results/${type}`);
    },
    
    // ========================================
    // Repurpose Endpoints
    // ========================================
    
    async uploadVideo(file) {
        return this.upload('/repurpose/upload', file);
    },
    
    async processVideo(videoPath, operation, options = {}) {
        return this.post('/repurpose/process', {
            video_path: videoPath,
            operation: operation,
            options: options
        });
    },
    
    async getProcessedVideos() {
        return this.get('/repurpose/processed');
    },
    
    // ========================================
    // Scheduler Endpoints
    // ========================================
    
    async getSchedule() {
        return this.get('/scheduler/schedule');
    },
    
    async addScheduledPost(data) {
        return this.post('/scheduler/schedule', data);
    },
    
    async removeScheduledPost(postId) {
        return this.delete(`/scheduler/schedule/${postId}`);
    },
    
    async controlAutoPost(action) {
        return this.post(`/scheduler/autopost/${action}`, {});
    },
    
    // ========================================
    // Data Endpoints
    // ========================================
    
    async getTrendingData() {
        return this.get('/data/trending');
    },
    
    async getHashtagData() {
        return this.get('/data/hashtags');
    },
    
    async getSoundData() {
        return this.get('/data/sounds');
    },
    
    async getCompetitorData() {
        return this.get('/data/competitors');
    },
    
    async getSystemStats() {
        return this.get('/data/stats');
    },
    
    async clearData(type) {
        return this.post(`/data/clear/${type}`, {});
    },
    
    async downloadData(category, filename) {
        window.open(`${this.baseURL}/data/download/${category}/${filename}`);
    }
};