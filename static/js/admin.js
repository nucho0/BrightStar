document.addEventListener('DOMContentLoaded', () => {

    const studentBody = document.getElementById('student-directory-body');
    const studentSearchInput = document.getElementById('studentSearchInput');

    function fetchStudents() {
        fetch('/dashboard/api/students/')
            .then(res => res.json())
            .then(data => {
                studentBody.innerHTML = '';
                let total = 0, riskCount = 0, totalScore = 0;
                data.forEach(s => {
                    total++;
                    totalScore += s.avg_score;
                    if(s.status === 'At Risk') riskCount++;
                    studentBody.innerHTML += `
                        <tr class="${s.status === 'At Risk' ? 'at-risk-row' : ''}">
                            <td>${s.name}</td>
                            <td>${s.class}</td>
                            <td>${s.avg_score.toFixed(1)}</td>
                            <td>${s.status}</td>
                        </tr>
                    `;
                });
                document.getElementById('totalStudentsMetric').textContent = total;
                document.getElementById('studentsAtRiskMetric').textContent = riskCount;
                document.getElementById('schoolAverageMetric').textContent = total > 0 ? (totalScore/total).toFixed(1)+'%' : '0%';
            });
    }

    fetchStudents();

    // Search
    studentSearchInput.addEventListener('input', () => {
        const q = studentSearchInput.value;
        fetch(`/dashboard/admin/search-students/?q=${q}`)
            .then(res => res.json())
            .then(data => {
                studentBody.innerHTML = '';
                data.forEach(s => {
                    studentBody.innerHTML += `
                        <tr class="${s.status === 'At Risk' ? 'at-risk-row' : ''}">
                            <td>${s.name}</td>
                            <td>${s.class}</td>
                            <td>${s.avg_score.toFixed(1)}</td>
                            <td>${s.status}</td>
                        </tr>
                    `;
                });
            });
    });

    // Release all results
    document.getElementById('releaseAllResultsButton')?.addEventListener('click', () => {
        fetch('/dashboard/admin/release-all/').then(() => fetchStudents());
    });

    // Unrelease all results
    document.getElementById('unreleaseAllResultsButton')?.addEventListener('click', () => {
        fetch('/dashboard/admin/unrelease-all/').then(() => fetchStudents());
    });
});
