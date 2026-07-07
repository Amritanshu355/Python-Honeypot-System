/**
 * Python Honeypot System - Main JavaScript
 */

document.addEventListener('DOMContentLoaded', function() {
    // Auto-refresh dashboard every 30 seconds
    if (window.location.pathname === '/') {
        setInterval(refreshDashboard, 30000);
    }
    
    // Initialize tooltips
    initTooltips();
    
    // Initialize any charts on the page
    initCharts();
});

/**
 * Refresh dashboard statistics
 */
function refreshDashboard() {
    fetch('/api/stats')
        .then(response => response.json())
        .then(data => {
            // Update statistics cards
            updateStatCard('total-attacks', data.total_attacks);
            updateStatCard('unique-ips', data.unique_ips);
            updateStatCard('today-attacks', data.today_attacks);
            updateStatCard('active-connections', data.active_connections);
        })
        .catch(error => console.error('Error refreshing dashboard:', error));
}

/**
 * Update a stat card value with animation
 */
function updateStatCard(id, value) {
    const element = document.getElementById(id);
    if (element) {
        const currentValue = parseInt(element.textContent);
        if (currentValue !== value) {
            element.textContent = value;
            element.classList.add('text-success');
            setTimeout(() => element.classList.remove('text-success'), 1000);
        }
    }
}

/**
 * Initialize Bootstrap tooltips
 */
function initTooltips() {
    var tooltipTriggerList = [].slice.call(
        document.querySelectorAll('[data-bs-toggle="tooltip"]')
    );
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

/**
 * Initialize charts if Chart.js is available
 */
function initCharts() {
    // Charts are initialized in template-specific JavaScript
}

/**
 * Format timestamp for display
 */
function formatTimestamp(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleString();
}

/**
 * Copy text to clipboard
 */
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(function() {
        showToast('Copied to clipboard!', 'success');
    });
}

/**
 * Show a toast notification
 */
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    toast.style.cssText = 'bottom: 20px; right: 20px; z-index: 9999;';
    toast.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    document.body.appendChild(toast);
    
    setTimeout(() => toast.remove(), 3000);
}

/**
 * Export functionality
 */
function exportData(format) {
    window.location.href = `/export/${format}`;
}
