document.addEventListener('DOMContentLoaded', function() {
    const overviewMapContainer = document.getElementById('overview-map-container');
    const distanceInfoContainer = document.getElementById('distance-info');
    const distanceContent = document.getElementById('distance-content');
    const summaryStatsContainer = document.getElementById('summary-stats');
    const exportOptionsContainer = document.getElementById('export-options');

    const closestDistanceEl = document.getElementById('closest-distance');
    const averageDistanceEl = document.getElementById('average-distance');
    const furthestDistanceEl = document.getElementById('furthest-distance');

    function fetchOverviewData() {
        fetch('/api/overview-map')
            .then(response => response.json())
            .then(data => {
                // Render Map
                if (data.map_html) {
                    overviewMapContainer.innerHTML = data.map_html;
                }

                // Process Branch Distances
                if (data.branch_distances) {
                    processDistanceData(data.branch_distances);
                }

                // Relocation Analysis
                if (data.relocation_analysis) {
                    renderRelocationAnalysis(data.relocation_analysis);
                }

                // Show containers
                distanceInfoContainer.style.display = 'block';
                summaryStatsContainer.style.display = 'block';
                exportOptionsContainer.style.display = 'block';
            })
            .catch(handleApiError);
    }

    function processDistanceData(branchDistances) {
        let allDistances = [];
        let distanceContent = '';

        // Collect and process distances
        Object.entries(branchDistances).forEach(([branch, details]) => {
            details.nearest.forEach(nearestBranch => {
                allDistances.push({
                    sourceBranch: branch,
                    targetBranch: nearestBranch.branch,
                    distance: nearestBranch.distance
                });
            });
        });

        // Sort distances
        allDistances.sort((a, b) => a.distance - b.distance);

        // Render distance content
        allDistances.slice(0, 10).forEach(entry => {
            distanceContent += `
                <div class="distance-entry">
                    <span class="branch-names">${entry.sourceBranch} ↔ ${entry.targetBranch}</span>
                    <span class="branch-distance">${entry.distance.toFixed(2)} m</span>
                </div>
            `;
        });

        document.getElementById('distance-content').innerHTML = distanceContent;

        // Update summary statistics
        const distances = allDistances.map(entry => entry.distance);
        closestDistanceEl.textContent = `${Math.min(...distances).toFixed(2)} m`;
        averageDistanceEl.textContent = `${(distances.reduce((a, b) => a + b, 0) / distances.length).toFixed(2)} m`;
        furthestDistanceEl.textContent = `${Math.max(...distances).toFixed(2)} m`;
    }

    function renderRelocationAnalysis(relocationData) {
        // Placeholder for future implementation
        console.log('Relocation Analysis:', relocationData);
    }

    function exportDistanceData(format) {
        // Placeholder export function
        showToast(`Exporting data in ${format.toUpperCase()} format`);
    }

    function printReport() {
        window.print();
    }

    // Attach global functions
    window.exportDistanceData = exportDistanceData;
    window.printReport = printReport;

    // Initial fetch
    fetchOverviewData();
});