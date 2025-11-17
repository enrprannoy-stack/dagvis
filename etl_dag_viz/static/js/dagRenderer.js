/**
 * DAG Renderer - Main visualization logic for ETL pipeline DAGs
 */

// Configuration constants
const CONFIG = {
    LANE_WIDTH: 300,
    LANE_SPACING: 50,
    NODE_WIDTH: 140,
    NODE_HEIGHT: 60,
    NODE_SPACING: 30,
    LANE_PADDING: 40,
    MARGIN: { top: 80, right: 20, bottom: 20, left: 20 },
    STAGE_ORDER: ['extract', 'transform', 'load'],
    STAGE_COLORS: {
        extract: '#3b82f6',
        transform: '#10b981',
        load: '#f59e0b'
    }
};

// Global state
let dagData = null;
let nodePositions = new Map();
let draggedNode = null;
let originalPosition = null;

/**
 * Main function to render the DAG
 */
async function renderDag() {
    try {
        // Fetch DAG data from API
        const response = await fetch('/api/dag');
        if (!response.ok) {
            throw new Error(`Failed to fetch DAG: ${response.statusText}`);
        }
        
        dagData = await response.json();
        
        // Get SVG element
        const svg = document.getElementById('dag-svg');
        if (!svg) {
            throw new Error('SVG element not found');
        }
        
        // Clear previous content
        svg.innerHTML = '';
        
        // Set up SVG dimensions
        const container = svg.parentElement;
        const width = container.clientWidth - CONFIG.MARGIN.left - CONFIG.MARGIN.right;
        const height = Math.max(600, calculateRequiredHeight());
        
        svg.setAttribute('width', width);
        svg.setAttribute('height', height);
        
        // Create main group with margins
        const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
        g.setAttribute('transform', `translate(${CONFIG.MARGIN.left}, ${CONFIG.MARGIN.top})`);
        svg.appendChild(g);
        
        // Create arrow marker definition
        createArrowMarker(svg);
        
        // Organize steps by stage
        const stepsByStage = organizeStepsByStage(dagData.steps);
        
        // Draw lanes
        drawLanes(g, stepsByStage, width);
        
        // Calculate node positions
        calculateNodePositions(stepsByStage);
        
        // Draw edges first (so they appear behind nodes)
        drawEdges(g, dagData.steps);
        
        // Draw nodes
        drawNodes(g, dagData.steps);
        
        // Set up detail panel handlers
        setupDetailPanel();
        
    } catch (error) {
        console.error('Error rendering DAG:', error);
        alert(`Failed to render DAG: ${error.message}`);
    }
}

/**
 * Create SVG arrow marker for edges
 */
function createArrowMarker(svg) {
    const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
    const marker = document.createElementNS('http://www.w3.org/2000/svg', 'marker');
    marker.setAttribute('id', 'arrowhead');
    marker.setAttribute('markerWidth', '10');
    marker.setAttribute('markerHeight', '10');
    marker.setAttribute('refX', '9');
    marker.setAttribute('refY', '3');
    marker.setAttribute('orient', 'auto');
    
    const polygon = document.createElementNS('http://www.w3.org/2000/svg', 'polygon');
    polygon.setAttribute('points', '0 0, 10 3, 0 6');
    polygon.setAttribute('fill', '#d1d5db');
    
    marker.appendChild(polygon);
    defs.appendChild(marker);
    svg.appendChild(defs);
}

/**
 * Organize steps by their stage
 */
function organizeStepsByStage(steps) {
    const organized = {
        extract: [],
        transform: [],
        load: []
    };
    
    steps.forEach(step => {
        organized[step.stage].push(step);
    });
    
    return organized;
}

/**
 * Calculate required height for the SVG
 */
function calculateRequiredHeight() {
    if (!dagData) return 600;
    
    const stepsByStage = organizeStepsByStage(dagData.steps);
    let maxSteps = 0;
    
    CONFIG.STAGE_ORDER.forEach(stage => {
        maxSteps = Math.max(maxSteps, stepsByStage[stage].length);
    });
    
    const requiredHeight = maxSteps * (CONFIG.NODE_HEIGHT + CONFIG.NODE_SPACING) + 
                          CONFIG.LANE_PADDING * 2 + CONFIG.MARGIN.top + CONFIG.MARGIN.bottom;
    
    return requiredHeight;
}

/**
 * Draw the three lanes (Extract, Transform, Load)
 */
function drawLanes(g, stepsByStage, width) {
    CONFIG.STAGE_ORDER.forEach((stage, index) => {
        const laneX = index * (CONFIG.LANE_WIDTH + CONFIG.LANE_SPACING);
        const laneHeight = calculateRequiredHeight() - CONFIG.MARGIN.top - CONFIG.MARGIN.bottom;
        
        // Lane background
        const laneRect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        laneRect.setAttribute('class', 'lane');
        laneRect.setAttribute('x', laneX);
        laneRect.setAttribute('y', 0);
        laneRect.setAttribute('width', CONFIG.LANE_WIDTH);
        laneRect.setAttribute('height', laneHeight);
        g.appendChild(laneRect);
        
        // Lane label
        const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        label.setAttribute('class', 'lane-label');
        label.setAttribute('x', laneX + CONFIG.LANE_WIDTH / 2);
        label.setAttribute('y', 30);
        label.textContent = stage.charAt(0).toUpperCase() + stage.slice(1);
        g.appendChild(label);
    });
}

/**
 * Calculate positions for all nodes
 */
function calculateNodePositions(stepsByStage) {
    nodePositions.clear();
    
    CONFIG.STAGE_ORDER.forEach((stage, stageIndex) => {
        const steps = stepsByStage[stage];
        const laneX = stageIndex * (CONFIG.LANE_WIDTH + CONFIG.LANE_SPACING) + 
                     (CONFIG.LANE_WIDTH - CONFIG.NODE_WIDTH) / 2;
        
        steps.forEach((step, stepIndex) => {
            const y = CONFIG.LANE_PADDING + stepIndex * (CONFIG.NODE_HEIGHT + CONFIG.NODE_SPACING);
            const x = laneX;
            
            nodePositions.set(step.id, { x, y, originalX: x, originalY: y });
        });
    });
}

/**
 * Draw all nodes
 */
function drawNodes(g, steps) {
    steps.forEach(step => {
        const pos = nodePositions.get(step.id);
        if (!pos) return;
        
        // Node rectangle
        const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        rect.setAttribute('class', `node node-${step.stage}`);
        rect.setAttribute('x', pos.x);
        rect.setAttribute('y', pos.y);
        rect.setAttribute('width', CONFIG.NODE_WIDTH);
        rect.setAttribute('height', CONFIG.NODE_HEIGHT);
        rect.setAttribute('rx', 8);
        rect.setAttribute('data-step-id', step.id);
        rect.setAttribute('data-original-x', pos.originalX);
        rect.setAttribute('data-original-y', pos.originalY);
        
        // Add drag handlers
        addDragHandlers(rect, step);
        
        // Add click handler
        rect.addEventListener('click', (e) => {
            e.stopPropagation();
            showNodeDetails(step);
        });
        
        g.appendChild(rect);
        
        // Node text
        const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        text.setAttribute('class', 'node-text');
        text.setAttribute('x', pos.x + CONFIG.NODE_WIDTH / 2);
        text.setAttribute('y', pos.y + CONFIG.NODE_HEIGHT / 2);
        text.textContent = step.method;
        text.setAttribute('data-step-id', step.id);
        g.appendChild(text);
    });
}

/**
 * Add drag handlers to a node
 */
function addDragHandlers(element, step) {
    let isDragging = false;
    let startX, startY, initialX, initialY;
    
    element.addEventListener('mousedown', (e) => {
        isDragging = true;
        draggedNode = element;
        const pos = nodePositions.get(step.id);
        
        startX = e.clientX;
        startY = e.clientY;
        initialX = pos.x;
        initialY = pos.y;
        originalPosition = { x: initialX, y: initialY };
        
        element.style.cursor = 'grabbing';
        e.preventDefault();
    });
    
    document.addEventListener('mousemove', (e) => {
        if (!isDragging || draggedNode !== element) return;
        
        const dx = e.clientX - startX;
        const dy = e.clientY - startY;
        
        // Get SVG transform to account for scaling
        const svg = document.getElementById('dag-svg');
        const svgRect = svg.getBoundingClientRect();
        const scaleX = svg.width.baseVal.value / svgRect.width;
        const scaleY = svg.height.baseVal.value / svgRect.height;
        
        const newX = initialX + (dx * scaleX);
        const newY = initialY + (dy * scaleY);
        
        // Update position
        element.setAttribute('x', newX);
        const text = document.querySelector(`text[data-step-id="${step.id}"]`);
        if (text) {
            text.setAttribute('x', newX + CONFIG.NODE_WIDTH / 2);
            text.setAttribute('y', newY + CONFIG.NODE_HEIGHT / 2);
        }
        
        // Update edges connected to this node
        updateEdgesForNode(step.id);
    });
    
    document.addEventListener('mouseup', () => {
        if (isDragging && draggedNode === element) {
            isDragging = false;
            element.style.cursor = 'move';
            
            // Animate back to original position
            animateBackToOriginal(element, step);
        }
    });
}

/**
 * Animate node back to its original position
 */
function animateBackToOriginal(element, step) {
    if (!originalPosition) return;
    
    const pos = nodePositions.get(step.id);
    const targetX = pos.originalX;
    const targetY = pos.originalY;
    
    // Use CSS transition for smooth animation
    element.style.transition = 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)';
    element.setAttribute('x', targetX);
    
    const text = document.querySelector(`text[data-step-id="${step.id}"]`);
    if (text) {
        text.style.transition = 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)';
        text.setAttribute('x', targetX + CONFIG.NODE_WIDTH / 2);
        text.setAttribute('y', targetY + CONFIG.NODE_HEIGHT / 2);
    }
    
    // Update edges
    updateEdgesForNode(step.id);
    
    // Remove transition after animation completes
    setTimeout(() => {
        element.style.transition = '';
        if (text) text.style.transition = '';
    }, 300);
}

/**
 * Draw edges between nodes based on dependencies
 */
function drawEdges(g, steps) {
    const edgeGroup = document.createElementNS('http://www.w3.org/2000/svg', 'g');
    edgeGroup.setAttribute('class', 'edges');
    g.appendChild(edgeGroup);
    
    steps.forEach(step => {
        if (!step.depends_on || step.depends_on.length === 0) return;
        
        const targetPos = nodePositions.get(step.id);
        if (!targetPos) return;
        
        step.depends_on.forEach(depId => {
            const sourcePos = nodePositions.get(depId);
            if (!sourcePos) return;
            
            const path = createEdgePath(sourcePos, targetPos);
            const pathElement = document.createElementNS('http://www.w3.org/2000/svg', 'path');
            pathElement.setAttribute('class', 'edge');
            pathElement.setAttribute('d', path);
            pathElement.setAttribute('data-source', depId);
            pathElement.setAttribute('data-target', step.id);
            edgeGroup.appendChild(pathElement);
        });
    });
}

/**
 * Create SVG path for an edge between two nodes
 */
function createEdgePath(sourcePos, targetPos) {
    const sourceX = sourcePos.x + CONFIG.NODE_WIDTH;
    const sourceY = sourcePos.y + CONFIG.NODE_HEIGHT / 2;
    const targetX = targetPos.x;
    const targetY = targetPos.y + CONFIG.NODE_HEIGHT / 2;
    
    // Create a curved path
    const midX = (sourceX + targetX) / 2;
    const controlPoint1X = sourceX + (targetX - sourceX) * 0.5;
    const controlPoint2X = targetX - (targetX - sourceX) * 0.5;
    
    return `M ${sourceX} ${sourceY} C ${controlPoint1X} ${sourceY}, ${controlPoint2X} ${targetY}, ${targetX} ${targetY}`;
}

/**
 * Update edges connected to a specific node
 */
function updateEdgesForNode(stepId) {
    const edges = document.querySelectorAll(`.edge[data-source="${stepId}"], .edge[data-target="${stepId}"]`);
    
    edges.forEach(edge => {
        const sourceId = edge.getAttribute('data-source');
        const targetId = edge.getAttribute('data-target');
        
        const sourcePos = nodePositions.get(sourceId);
        const targetPos = nodePositions.get(targetId);
        
        if (sourcePos && targetPos) {
            // Get current positions from DOM (accounting for drag)
            const sourceRect = document.querySelector(`rect[data-step-id="${sourceId}"]`);
            const targetRect = document.querySelector(`rect[data-step-id="${targetId}"]`);
            
            if (sourceRect && targetRect) {
                const currentSourceX = parseFloat(sourceRect.getAttribute('x'));
                const currentSourceY = parseFloat(sourceRect.getAttribute('y'));
                const currentTargetX = parseFloat(targetRect.getAttribute('x'));
                const currentTargetY = parseFloat(targetRect.getAttribute('y'));
                
                const currentSourcePos = {
                    x: currentSourceX,
                    y: currentSourceY
                };
                const currentTargetPos = {
                    x: currentTargetX,
                    y: currentTargetY
                };
                
                const path = createEdgePath(currentSourcePos, currentTargetPos);
                edge.setAttribute('d', path);
            }
        }
    });
}

/**
 * Show node details in the side panel
 */
function showNodeDetails(step) {
    const panel = document.getElementById('detail-panel');
    const content = document.getElementById('detail-content');
    
    content.innerHTML = `
        <div class="detail-section">
            <h3>Step ID</h3>
            <div class="detail-value">${escapeHtml(step.id)}</div>
        </div>
        
        <div class="detail-section">
            <h3>Stage</h3>
            <div class="detail-value">${escapeHtml(step.stage)}</div>
        </div>
        
        <div class="detail-section">
            <h3>Module</h3>
            <div class="detail-value code">${escapeHtml(step.module)}</div>
        </div>
        
        <div class="detail-section">
            <h3>Method</h3>
            <div class="detail-value code">${escapeHtml(step.method)}</div>
        </div>
        
        <div class="detail-section">
            <h3>Depends On</h3>
            ${step.depends_on && step.depends_on.length > 0 
                ? `<ul class="detail-list">${step.depends_on.map(dep => `<li>${escapeHtml(dep)}</li>`).join('')}</ul>`
                : '<div class="detail-value">None</div>'}
        </div>
        
        <div class="detail-section">
            <h3>Input Parameters</h3>
            <div class="detail-value code">${JSON.stringify(step.input_params, null, 2)}</div>
        </div>
    `;
    
    panel.classList.remove('hidden');
}

/**
 * Setup detail panel event handlers
 */
function setupDetailPanel() {
    const closeBtn = document.getElementById('close-detail');
    const panel = document.getElementById('detail-panel');
    
    if (closeBtn) {
        closeBtn.addEventListener('click', () => {
            panel.classList.add('hidden');
        });
    }
    
    // Close on click outside
    document.addEventListener('click', (e) => {
        if (!panel.contains(e.target) && !e.target.closest('.node')) {
            panel.classList.add('hidden');
        }
    });
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', renderDag);
} else {
    renderDag();
}

// Re-render on window resize
let resizeTimeout;
window.addEventListener('resize', () => {
    clearTimeout(resizeTimeout);
    resizeTimeout = setTimeout(renderDag, 250);
});

