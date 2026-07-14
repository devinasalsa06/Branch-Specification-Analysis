document.addEventListener('DOMContentLoaded', function() {
    const branchSelector = document.getElementById('branch-selector');
    const analyzeBtn = document.getElementById('analyze-btn');
    const clearBtn = document.getElementById('clear-btn');
    const branchAnalysisContainer = document.getElementById('branch-analysis-container');
    const detailMapContainer = document.getElementById('detail-map-container');
    const poiStatsContainer = document.getElementById('poi-stats-container');
    const branchInfoContainer = document.getElementById('branch-info');
    const areaAnalysisContainer = document.getElementById('area-analysis');
    const competitorSection = document.getElementById('competitor-section');
    const competitorContent = document.getElementById('competitor-content');
    const recommendationsSection = document.getElementById('recommendations-section');
    const recommendationsContent = document.getElementById('recommendations-content');

    // Enable/Disable analyze button based on branch selection
    branchSelector.addEventListener('change', function() {
        analyzeBtn.disabled = !this.value;
    });

    function analyzeBranch() {
        const selectedBranch = branchSelector.value;
        
        // Reset previous analysis
        clearAnalysis();

        // Fetch branch details
        fetch(`/api/branch-detail/${selectedBranch}`)
            .then(response => response.json())
            .then(data => {
                // Render map
                if (data.map_html) {
                    detailMapContainer.innerHTML = data.map_html;
                }

                // Render POI Statistics
                renderPOIStats(data.poi_stats);

                // Show analysis container
                branchAnalysisContainer.style.display = 'block';
                clearBtn.style.display = 'inline-block';
            })
            .catch(handleApiError);
    }

    function renderPOIStats(stats) {
        const categories = [
            'total_poi', 'banks', 'shopping', 
            'business_office', 'healthcare', 
            'education', 'transportation'
        ];

        let statsHTML = '';
        categories.forEach(category => {
            statsHTML += `
                <div class="col-md-2 col-sm-4 mb-3">
                    <div class="poi-stat-card" onclick="showPOIDetails('${category}')">
                        <i class="fas fa-info-circle poi-stat-icon"></i>
                        <span class="poi-stat-number">${stats[category] || 0}</span>
                        <span class="poi-stat-label">${category.replace('_', ' ')}</span>
                    </div>
                </div>
            `;
        });

        poiStatsContainer.innerHTML = statsHTML;
    }

    function showPOIDetails(category) {
        const selectedBranch = branchSelector.value;
        
        fetch(`/api/poi-details/${selectedBranch}/${category}`)
            .then(response => response.json())
            .then(data => {
                // Create modal or popup with POI details
                let poiTableHTML = `
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Name</th>
                                <th>Category</th>
                                <th>Distance (m)</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${data.pois.map(poi => `
                                <tr>
                                    <td>${poi.name}</td>
                                    <td>${poi.category}</td>
                                    <td>${poi.distance}</td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                `;

                // Show modal or custom popup
                const modalHTML = `
                    <div class="modal fade" id="poiDetailsModal" tabindex="-1">
                        <div class="modal-dialog modal-lg">
                            <div class="modal-content">
                                <div class="modal-header">
                                    <h5 class="modal-title">${category.replace('_', ' ').toUpperCase()} Details for ${selectedBranch}</h5>
                                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                                </div>
                                <div class="modal-body">
                                    ${poiTableHTML}
                                </div>
                            </div>
                        </div>
                    </div>
                `;

                // Create and show modal
                const tempDiv = document.createElement('div');
                tempDiv.innerHTML = modalHTML;
                document.body.appendChild(tempDiv.firstChild);
                
                const poiModal = new bootstrap.Modal(document.getElementById('poiDetailsModal'));
                poiModal.show();
            })
            .catch(handleApiError);
    }

    function clearAnalysis() {
        branchAnalysisContainer.style.display = 'none';
        clearBtn.style.display = 'none';
        branchSelector.value = '';
        analyzeBtn.disabled = true;
    }

    // Attach global functions
    window.analyzeBranch = analyzeBranch;
    window.clearAnalysis = clearAnalysis;
    window.showPOIDetails = showPOIDetails;
});