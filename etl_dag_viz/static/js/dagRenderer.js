/**
 * DAG Renderer - Main visualization logic for ETL pipeline DAGs
 */

// Configuration constants
const CONFIG = {
    LANE_WIDTH: 300,
    LANE_SPACING: 50,
    NODE_MIN_WIDTH: 120,
    NODE_HEIGHT: 60,
    NODE_PADDING: 12, // Horizontal padding for text
    NODE_SPACING: 50, // Increased spacing between nodes in same block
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
let nodeWidths = new Map(); // Store calculated widths per node
let nodeStages = new Map(); // Store stage for each node
let draggedNode = null;
let originalPosition = null;
let selectedNodeId = null;

/**
 * Calculate text width for a given string
 */
function calculateTextWidth(text, fontSize = 14) {
    const canvas = document.createElement('canvas');
    const context = canvas.getContext('2d');
    context.font = `${fontSize}px -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif`;
    return context.measureText(text).width;
}

/**
 * Calculate node width based on step ID (step name)
 */
function calculateNodeWidth(stepId) {
    const textWidth = calculateTextWidth(stepId, 14);
    return Math.max(CONFIG.NODE_MIN_WIDTH, textWidth + CONFIG.NODE_PADDING * 2);
}

/**
 * Main function to render the DAG
 */
async function renderDag() {
    try {
        // Use embedded DAG data
        dagData = window.embeddedDagData;
        
        if (!dagData) {
            // Fallback: try to fetch from API
            const response = await fetch('/api/dag');
            if (!response.ok) {
                throw new Error(`Failed to fetch DAG: ${response.statusText}`);
            }
            dagData = await response.json();
        }
        
        // Get SVG element
        const svg = document.getElementById('dag-svg');
        if (!svg) {
            throw new Error('SVG element not found');
        }
        
        // Clear previous content
        svg.innerHTML = '';
        selectedNodeId = null;
        
        // Set up SVG dimensions - use full viewport
        const container = svg.parentElement;
        const containerWidth = container.clientWidth || window.innerWidth;
        const containerHeight = container.clientHeight || window.innerHeight;
        
        // Use most of the screen
        const width = containerWidth - CONFIG.MARGIN.left - CONFIG.MARGIN.right;
        const height = Math.max(containerHeight - CONFIG.MARGIN.top - CONFIG.MARGIN.bottom, calculateRequiredHeight());
        
        svg.setAttribute('width', width);
        svg.setAttribute('height', height);
        svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
        svg.style.width = '100%';
        svg.style.height = '100%';
        
        // Create main group with margins
        const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
        g.setAttribute('transform', `translate(${CONFIG.MARGIN.left}, ${CONFIG.MARGIN.top})`);
        svg.appendChild(g);
        
        // Create arrow marker definition
        createArrowMarker(svg);
        
        // Organize steps by stage
        const stepsByStage = organizeStepsByStage(dagData.steps);
        
        // Calculate node widths first (based on step ID)
        dagData.steps.forEach(step => {
            const width = calculateNodeWidth(step.id);
            nodeWidths.set(step.id, width);
            nodeStages.set(step.id, step.stage);
        });
        
        // Draw lanes (adjust width based on max node width in each lane)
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
 * Smaller arrow head with proper alignment - base centered, tip touches node edge
 */
function createArrowMarker(svg) {
    const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
    const marker = document.createElementNS('http://www.w3.org/2000/svg', 'marker');
    marker.setAttribute('id', 'arrowhead');
    // Smaller marker size
    marker.setAttribute('markerWidth', '6');
    marker.setAttribute('markerHeight', '6');
    // refX positions the arrow tip at the end of the path (tip touches node edge)
    // refY centers the arrow vertically (base is centered)
    marker.setAttribute('refX', '5.5'); // Tip position - slightly less than width to touch edge
    marker.setAttribute('refY', '3'); // Center vertically
    marker.setAttribute('orient', 'auto');
    
    // Smaller arrow head triangle: base at left (0,0 to 0,6), tip at right (6,3)
    // This creates a triangle with base on left, tip on right
    const polygon = document.createElementNS('http://www.w3.org/2000/svg', 'polygon');
    polygon.setAttribute('points', '0 0, 6 3, 0 6'); // Smaller triangle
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
    // Calculate max node width per lane to adjust lane width
    const laneWidths = CONFIG.STAGE_ORDER.map((stage, index) => {
        const steps = stepsByStage[stage];
        let maxWidth = CONFIG.NODE_MIN_WIDTH;
        steps.forEach(step => {
            maxWidth = Math.max(maxWidth, nodeWidths.get(step.id) || CONFIG.NODE_MIN_WIDTH);
        });
        return Math.max(CONFIG.LANE_WIDTH, maxWidth + 40); // Add padding
    });
    
    // Calculate total width needed
    const totalLanesWidth = laneWidths.reduce((sum, w) => sum + w, 0) + 
                           CONFIG.LANE_SPACING * (CONFIG.STAGE_ORDER.length - 1);
    
    // Center lanes if total width is less than available width
    let startX = 0;
    if (totalLanesWidth < width) {
        startX = (width - totalLanesWidth) / 2;
    }
    
    CONFIG.STAGE_ORDER.forEach((stage, index) => {
        const laneX = startX + laneWidths.slice(0, index).reduce((sum, w) => sum + w + CONFIG.LANE_SPACING, 0);
        const laneWidth = laneWidths[index];
        const laneHeight = calculateRequiredHeight() - CONFIG.MARGIN.top - CONFIG.MARGIN.bottom;
        
        // Lane background
        const laneRect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        laneRect.setAttribute('class', 'lane');
        laneRect.setAttribute('x', laneX);
        laneRect.setAttribute('y', 0);
        laneRect.setAttribute('width', laneWidth);
        laneRect.setAttribute('height', laneHeight);
        g.appendChild(laneRect);
        
        // Lane label
        const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        label.setAttribute('class', 'lane-label');
        label.setAttribute('x', laneX + laneWidth / 2);
        label.setAttribute('y', 30);
        label.textContent = stage.charAt(0).toUpperCase() + stage.slice(1);
        g.appendChild(label);
    });
}

/**
 * Calculate positions for all nodes with improved layout
 * Allows horizontal offsets to reduce edge crossings
 */
function calculateNodePositions(stepsByStage) {
    nodePositions.clear();
    
    // Calculate lane widths and positions
    const laneWidths = CONFIG.STAGE_ORDER.map((stage, index) => {
        const steps = stepsByStage[stage];
        let maxWidth = CONFIG.NODE_MIN_WIDTH;
        steps.forEach(step => {
            maxWidth = Math.max(maxWidth, nodeWidths.get(step.id) || CONFIG.NODE_MIN_WIDTH);
        });
        return Math.max(CONFIG.LANE_WIDTH, maxWidth + 80); // More space for horizontal offsets
    });
    
    const container = document.getElementById('dag-svg').parentElement;
    const containerWidth = container.clientWidth || window.innerWidth;
    const width = containerWidth - CONFIG.MARGIN.left - CONFIG.MARGIN.right;
    const totalLanesWidth = laneWidths.reduce((sum, w) => sum + w, 0) + 
                           CONFIG.LANE_SPACING * (CONFIG.STAGE_ORDER.length - 1);
    let startX = 0;
    if (totalLanesWidth < width) {
        startX = (width - totalLanesWidth) / 2;
    }
    
    // Build dependency graph for better layout
    const dependencyMap = new Map();
    dagData.steps.forEach(step => {
        if (step.depends_on && step.depends_on.length > 0) {
            step.depends_on.forEach(depId => {
                if (!dependencyMap.has(depId)) {
                    dependencyMap.set(depId, []);
                }
                dependencyMap.get(depId).push(step.id);
            });
        }
    });
    
    CONFIG.STAGE_ORDER.forEach((stage, stageIndex) => {
        const steps = stepsByStage[stage];
        const laneX = startX + laneWidths.slice(0, stageIndex).reduce((sum, w) => sum + w + CONFIG.LANE_SPACING, 0);
        const laneWidth = laneWidths[stageIndex];
        
        // Calculate horizontal offsets to reduce edge crossings
        const horizontalOffsets = calculateHorizontalOffsets(steps, dependencyMap);
        
        steps.forEach((step, stepIndex) => {
            const nodeWidth = nodeWidths.get(step.id) || CONFIG.NODE_MIN_WIDTH;
            const horizontalOffset = horizontalOffsets.get(step.id) || 0;
            const x = laneX + (laneWidth - nodeWidth) / 2 + horizontalOffset; // Center + offset
            const y = CONFIG.LANE_PADDING + stepIndex * (CONFIG.NODE_HEIGHT + CONFIG.NODE_SPACING);
            
            nodePositions.set(step.id, { x, y, originalX: x, originalY: y, width: nodeWidth });
        });
    });
}

/**
 * Calculate horizontal offsets for nodes to reduce edge crossings
 */
function calculateHorizontalOffsets(steps, dependencyMap) {
    const offsets = new Map();
    const maxOffset = 40; // Maximum horizontal offset
    
    steps.forEach((step, index) => {
        // Check how many dependencies this step has and their positions
        let offset = 0;
        
        if (step.depends_on && step.depends_on.length > 0) {
            // Find average position of dependencies
            let avgDepIndex = 0;
            let depCount = 0;
            
            step.depends_on.forEach(depId => {
                const depIndex = steps.findIndex(s => s.id === depId);
                if (depIndex >= 0) {
                    avgDepIndex += depIndex;
                    depCount++;
                }
            });
            
            if (depCount > 0) {
                avgDepIndex = avgDepIndex / depCount;
                // Offset towards the average dependency position
                const diff = avgDepIndex - index;
                offset = Math.max(-maxOffset, Math.min(maxOffset, diff * 8));
            }
        }
        
        // Also consider nodes that depend on this one
        const dependents = dependencyMap.get(step.id) || [];
        if (dependents.length > 0) {
            let avgDependentIndex = 0;
            dependents.forEach(depId => {
                const depIndex = steps.findIndex(s => s.id === depId);
                if (depIndex >= 0) {
                    avgDependentIndex += depIndex;
                }
            });
            avgDependentIndex = avgDependentIndex / dependents.length;
            const diff = index - avgDependentIndex;
            offset += Math.max(-maxOffset / 2, Math.min(maxOffset / 2, diff * 4));
        }
        
        offsets.set(step.id, offset);
    });
    
    return offsets;
}

/**
 * Draw all nodes
 */
function drawNodes(g, steps) {
    steps.forEach(step => {
        const pos = nodePositions.get(step.id);
        if (!pos) return;
        
        const nodeWidth = pos.width || CONFIG.NODE_MIN_WIDTH;
        
        // Create a group to keep rect and text together
        const nodeGroup = document.createElementNS('http://www.w3.org/2000/svg', 'g');
        nodeGroup.setAttribute('data-step-id', step.id);
        nodeGroup.setAttribute('data-original-x', pos.originalX);
        nodeGroup.setAttribute('data-original-y', pos.originalY);
        nodeGroup.setAttribute('data-node-width', nodeWidth);
        nodeGroup.setAttribute('transform', `translate(${pos.x}, ${pos.y})`);
        
        // Node rectangle
        const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        rect.setAttribute('class', `node node-${step.stage}`);
        rect.setAttribute('x', 0);
        rect.setAttribute('y', 0);
        rect.setAttribute('width', nodeWidth);
        rect.setAttribute('height', CONFIG.NODE_HEIGHT);
        rect.setAttribute('rx', 8);
        
        // Add drag handlers
        addDragHandlers(nodeGroup, step, rect);
        
        // Add click handler
        rect.addEventListener('click', (e) => {
            e.stopPropagation();
            highlightNodeConnections(step.id);
            showNodeDetails(step);
        });
        
        nodeGroup.appendChild(rect);
        
        // Node text - display step ID (step name) for uniqueness
        const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        text.setAttribute('class', 'node-text');
        text.setAttribute('x', nodeWidth / 2);
        text.setAttribute('y', CONFIG.NODE_HEIGHT / 2);
        text.textContent = step.id;
        nodeGroup.appendChild(text);
        
        g.appendChild(nodeGroup);
    });
}

/**
 * Highlight node connections (edges and connected nodes)
 * Also scales up the selected node for better visibility
 */
function highlightNodeConnections(stepId) {
    // Remove previous highlights and scales
    document.querySelectorAll('g[data-step-id]').forEach(group => {
        const rect = group.querySelector('rect');
        if (rect) {
            rect.classList.remove('node-highlighted', 'node-connected');
        }
        // Reset scale
        group.style.transform = group.getAttribute('transform') || '';
    });
    document.querySelectorAll('.edge').forEach(edge => {
        edge.classList.remove('edge-highlighted');
    });
    
    selectedNodeId = stepId;
    
    // Find all connected nodes
    const connectedNodeIds = new Set();
    
    // Find nodes that this node depends on (incoming)
    dagData.steps.forEach(step => {
        if (step.depends_on && step.depends_on.includes(stepId)) {
            connectedNodeIds.add(step.id);
        }
    });
    
    // Find nodes this node depends on (outgoing)
    const currentStep = dagData.steps.find(s => s.id === stepId);
    if (currentStep && currentStep.depends_on) {
        currentStep.depends_on.forEach(depId => {
            connectedNodeIds.add(depId);
        });
    }
    
    // Highlight and scale up the selected node
    const selectedGroup = document.querySelector(`g[data-step-id="${stepId}"]`);
    if (selectedGroup) {
        const rect = selectedGroup.querySelector('rect');
        if (rect) {
            rect.classList.add('node-highlighted');
        }
        // Scale up the node group (1.2x = 20% bigger)
        const currentTransform = selectedGroup.getAttribute('transform') || 'translate(0, 0)';
        selectedGroup.style.transition = 'transform 0.3s cubic-bezier(0.4, 0, 0.2, 1)';
        selectedGroup.style.transform = currentTransform + ' scale(1.2)';
        selectedGroup.style.transformOrigin = 'center center';
    }
    
    // Highlight connected nodes
    connectedNodeIds.forEach(connectedId => {
        const connectedGroup = document.querySelector(`g[data-step-id="${connectedId}"]`);
        if (connectedGroup) {
            const rect = connectedGroup.querySelector('rect');
            if (rect) {
                rect.classList.add('node-connected');
            }
        }
    });
    
    // Highlight edges - only edges directly connected to the selected node
    document.querySelectorAll('.edge').forEach(edge => {
        const sourceId = edge.getAttribute('data-source');
        const targetId = edge.getAttribute('data-target');
        
        // Only highlight edges where the selected node is either source or target
        if (sourceId === stepId || targetId === stepId) {
            edge.classList.add('edge-highlighted');
        }
    });
}

/**
 * Add drag handlers to a node
 */
function addDragHandlers(nodeGroup, step, rect) {
    let isDragging = false;
    let startX, startY, initialX, initialY;
    
    rect.addEventListener('mousedown', (e) => {
        isDragging = true;
        draggedNode = nodeGroup;
        const pos = nodePositions.get(step.id);
        
        // Get mouse position in SVG coordinates
        const svg = document.getElementById('dag-svg');
        const svgPoint = svg.createSVGPoint();
        svgPoint.x = e.clientX;
        svgPoint.y = e.clientY;
        const ctm = svg.getScreenCTM();
        if (ctm) {
            const inverseCTM = ctm.inverse();
            const svgCoords = svgPoint.matrixTransform(inverseCTM);
            startX = svgCoords.x;
            startY = svgCoords.y;
        } else {
            startX = e.clientX;
            startY = e.clientY;
        }
        
        initialX = pos.x;
        initialY = pos.y;
        originalPosition = { x: initialX, y: initialY };
        
        rect.style.cursor = 'grabbing';
        e.preventDefault();
        e.stopPropagation();
    });
    
    document.addEventListener('mousemove', (e) => {
        if (!isDragging || draggedNode !== nodeGroup) return;
        
        // Get mouse position in SVG coordinates
        const svg = document.getElementById('dag-svg');
        const svgPoint = svg.createSVGPoint();
        svgPoint.x = e.clientX;
        svgPoint.y = e.clientY;
        const ctm = svg.getScreenCTM();
        
        let currentX, currentY;
        if (ctm) {
            const inverseCTM = ctm.inverse();
            const svgCoords = svgPoint.matrixTransform(inverseCTM);
            currentX = svgCoords.x;
            currentY = svgCoords.y;
        } else {
            currentX = e.clientX;
            currentY = e.clientY;
        }
        
        // Calculate new position (free movement)
        const dx = currentX - startX;
        const dy = currentY - startY;
        const newX = initialX + dx;
        const newY = initialY + dy;
        
        // Update group transform (moves both rect and text together)
        nodeGroup.setAttribute('transform', `translate(${newX}, ${newY})`);
        
        // Update edges connected to this node
        updateEdgesForNode(step.id);
    });
    
    document.addEventListener('mouseup', () => {
        if (isDragging && draggedNode === nodeGroup) {
            isDragging = false;
            rect.style.cursor = 'move';
            
            // Animate back to original position
            animateBackToOriginal(nodeGroup, step);
        }
    });
}

/**
 * Animate node back to its original position
 */
function animateBackToOriginal(nodeGroup, step) {
    if (!originalPosition) return;
    
    const pos = nodePositions.get(step.id);
    const targetX = pos.originalX;
    const targetY = pos.originalY;
    
    // Use CSS transition for smooth animation on the transform
    nodeGroup.style.transition = 'transform 0.3s cubic-bezier(0.4, 0, 0.2, 1)';
    nodeGroup.setAttribute('transform', `translate(${targetX}, ${targetY})`);
    
    // Update edges
    updateEdgesForNode(step.id);
    
    // Remove transition after animation completes
    setTimeout(() => {
        nodeGroup.style.transition = '';
    }, 300);
}

/**
 * Draw edges between nodes based on dependencies
 * Handles overlapping edges with offsets
 */
function drawEdges(g, steps) {
    const edgeGroup = document.createElementNS('http://www.w3.org/2000/svg', 'g');
    edgeGroup.setAttribute('class', 'edges');
    g.appendChild(edgeGroup);
    
    // Track edges to detect overlaps
    const edgeMap = new Map(); // key: "sourceId-targetId", value: count
    
    steps.forEach(step => {
        if (!step.depends_on || step.depends_on.length === 0) return;
        
        const targetPos = nodePositions.get(step.id);
        if (!targetPos) return;
        
        step.depends_on.forEach((depId, depIndex) => {
            const sourcePos = nodePositions.get(depId);
            if (!sourcePos) return;
            
            // Create edge key for overlap detection
            const edgeKey = `${depId}-${step.id}`;
            const edgeCount = edgeMap.get(edgeKey) || 0;
            edgeMap.set(edgeKey, edgeCount + 1);
            
            // Calculate offset for overlapping edges
            const offset = calculateEdgeOffset(depId, step.id, depIndex, steps);
            
            const path = createEdgePath(sourcePos, targetPos, depId, step.id, offset);
            const pathElement = document.createElementNS('http://www.w3.org/2000/svg', 'path');
            pathElement.setAttribute('class', 'edge');
            pathElement.setAttribute('d', path);
            pathElement.setAttribute('data-source', depId);
            pathElement.setAttribute('data-target', step.id);
            pathElement.setAttribute('data-offset', offset);
            edgeGroup.appendChild(pathElement);
        });
    });
}

/**
 * Calculate offset for edge to avoid overlaps
 */
function calculateEdgeOffset(sourceId, targetId, depIndex, allSteps) {
    const sourceStage = nodeStages.get(sourceId);
    const targetStage = nodeStages.get(targetId);
    
    // For same-stage edges, use vertical offset
    if (sourceStage === targetStage) {
        // Offset based on index to spread out multiple edges
        return (depIndex - 0.5) * 12; // ±6px offset per edge
    }
    
    // For cross-stage edges, use horizontal offset
    return (depIndex - 0.5) * 8; // ±4px offset per edge
}

/**
 * Create SVG path for an edge between two nodes
 * Handles both same-stage (curved vertical) and cross-stage (curved horizontal) connections
 * @param {Object} sourcePos - Source node position
 * @param {Object} targetPos - Target node position
 * @param {string} sourceId - Source node ID
 * @param {string} targetId - Target node ID
 * @param {number} offset - Offset to avoid overlaps (default 0)
 */
function createEdgePath(sourcePos, targetPos, sourceId, targetId, offset = 0) {
    const sourceStage = nodeStages.get(sourceId);
    const targetStage = nodeStages.get(targetId);
    const sourceWidth = sourcePos.width || CONFIG.NODE_MIN_WIDTH;
    const targetWidth = targetPos.width || CONFIG.NODE_MIN_WIDTH;
    
    // Arrow head positioning
    // The path should end slightly before the node edge, and the arrow tip extends to touch it
    // For a 6px arrow with refX=5.5, the tip extends 0.5px beyond the path end
    const ARROW_TIP_EXTENSION = 0.5;
    
    // Check if nodes are in the same stage (vertical connection)
    if (sourceStage === targetStage) {
        // Curved vertical arrow for same-stage connections
        const sourceX = sourcePos.x + sourceWidth / 2 + offset;
        const sourceY = sourcePos.y + CONFIG.NODE_HEIGHT;
        const targetX = targetPos.x + targetWidth / 2 + offset;
        // Path ends slightly above node edge, arrow tip extends down to touch it
        const targetY = targetPos.y - ARROW_TIP_EXTENSION;
        
        // Create a smooth curved path (S-curve)
        const midY = (sourceY + targetY) / 2;
        const curveAmount = Math.abs(targetY - sourceY) * 0.3; // 30% of distance
        
        // Use cubic bezier for smooth S-curve
        const controlPoint1Y = sourceY + curveAmount;
        const controlPoint2Y = targetY - curveAmount;
        
        return `M ${sourceX} ${sourceY} C ${sourceX} ${controlPoint1Y}, ${targetX} ${controlPoint2Y}, ${targetX} ${targetY}`;
    } else {
        // Curved horizontal arrow for cross-stage connections
        const sourceX = sourcePos.x + sourceWidth;
        const sourceY = sourcePos.y + CONFIG.NODE_HEIGHT / 2 + offset;
        // Path ends at node edge, arrow tip extends slightly to touch it
        const targetX = targetPos.x - ARROW_TIP_EXTENSION;
        const targetY = targetPos.y + CONFIG.NODE_HEIGHT / 2 + offset;
        
        // Create a curved path with smooth bezier
        const controlPoint1X = sourceX + (targetX - sourceX) * 0.5;
        const controlPoint2X = targetX - (targetX - sourceX) * 0.5;
        
        return `M ${sourceX} ${sourceY} C ${controlPoint1X} ${sourceY}, ${controlPoint2X} ${targetY}, ${targetX} ${targetY}`;
    }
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
            // Get current positions from DOM (accounting for drag via transform)
            const sourceGroup = document.querySelector(`g[data-step-id="${sourceId}"]`);
            const targetGroup = document.querySelector(`g[data-step-id="${targetId}"]`);
            
            if (sourceGroup && targetGroup) {
                // Get transform values
                const sourceTransform = sourceGroup.getAttribute('transform');
                const targetTransform = targetGroup.getAttribute('transform');
                
                let currentSourceX = sourcePos.originalX;
                let currentSourceY = sourcePos.originalY;
                let currentTargetX = targetPos.originalX;
                let currentTargetY = targetPos.originalY;
                
                // Parse transform translate values
                if (sourceTransform) {
                    const match = sourceTransform.match(/translate\(([^,]+),\s*([^)]+)\)/);
                    if (match) {
                        currentSourceX = parseFloat(match[1]);
                        currentSourceY = parseFloat(match[2]);
                    }
                }
                
                if (targetTransform) {
                    const match = targetTransform.match(/translate\(([^,]+),\s*([^)]+)\)/);
                    if (match) {
                        currentTargetX = parseFloat(match[1]);
                        currentTargetY = parseFloat(match[2]);
                    }
                }
                
                const sourceWidth = parseFloat(sourceGroup.getAttribute('data-node-width') || CONFIG.NODE_MIN_WIDTH);
                const targetWidth = parseFloat(targetGroup.getAttribute('data-node-width') || CONFIG.NODE_MIN_WIDTH);
                
                const currentSourcePos = {
                    x: currentSourceX,
                    y: currentSourceY,
                    width: sourceWidth
                };
                const currentTargetPos = {
                    x: currentTargetX,
                    y: currentTargetY,
                    width: targetWidth
                };
                
                // Get offset from edge data if available
                const edgeOffset = parseFloat(edge.getAttribute('data-offset')) || 0;
                const path = createEdgePath(currentSourcePos, currentTargetPos, sourceId, targetId, edgeOffset);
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
            // Clear highlights when closing panel
            document.querySelectorAll('.node').forEach(node => {
                node.classList.remove('node-highlighted', 'node-connected');
            });
            document.querySelectorAll('.edge').forEach(edge => {
                edge.classList.remove('edge-highlighted');
            });
            selectedNodeId = null;
        });
    }
    
    // Close on click outside
    document.addEventListener('click', (e) => {
        if (!panel.contains(e.target) && !e.target.closest('g[data-step-id]')) {
            panel.classList.add('hidden');
            // Clear highlights when closing panel
            document.querySelectorAll('g[data-step-id]').forEach(group => {
                const rect = group.querySelector('rect');
                if (rect) {
                    rect.classList.remove('node-highlighted', 'node-connected');
                }
                // Reset scale
                const transform = group.getAttribute('transform') || '';
                group.style.transform = transform;
                group.style.transition = '';
            });
            document.querySelectorAll('.edge').forEach(edge => {
                edge.classList.remove('edge-highlighted');
            });
            selectedNodeId = null;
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
