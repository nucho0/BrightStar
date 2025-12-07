document.addEventListener("DOMContentLoaded", function () {
    const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');

    // Helper fetch with CSRF
    async function djangoFetch(url, opts = {}) {
        const headers = opts.headers || {};
        headers['X-CSRFToken'] = csrfToken;
        headers['X-Requested-With'] = 'XMLHttpRequest';
        opts.headers = headers;
        return fetch(url, opts);
    }

    // Elements
    const studentSelect = document.getElementById("studentSelect");
    const subjectSelect = document.getElementById("subjectSelect");
    const examSelect = document.getElementById("examSelect");
    const marksInput = document.getElementById("marks");
    const commentInput = document.getElementById("comment");
    const addUpdateForm = document.getElementById("addUpdateMarkForm");
    const summaryBody = document.getElementById("summaryExamTableBody");
    const messageBox = document.getElementById("addUpdateMarkMessage");

    const modal = document.getElementById("addExamResultModal");
    const modalClose = modal.querySelector(".close-button");
    const modalForm = document.getElementById("addExamResultFormModal");
    const modalStudentSelect = document.getElementById("modalResultStudentSelect");
    const modalSubjectSelect = document.getElementById("modalResultSubjectSelect");
    const modalExamSelect = document.getElementById("modalResultExamSelect");
    const modalScore = document.getElementById("modalResultScore");
    const modalComment = document.getElementById("modalResultComment");
    const modalMessageBox = document.getElementById("addExamResultMessageModal");

    const addExamResultBtn = document.getElementById("addExamResultButton");
    const refreshDataBtn = document.getElementById("refreshDataButton");

    // --------------------------
    // Fetch teacher data
    // --------------------------
async function fetchTeacherData() {
    try {
        const response = await fetch("/teacher/api/students-subjects/");
        const data = await response.json();  // Parse JSON safely

        // Ensure students is an array
        const students = Array.isArray(data.students) ? data.students : [];

        populateSummary(students);

    } catch (err) {
        console.error("Error fetching teacher data:", err);
    }
}

function populateSummary(students) {
    students.forEach(student => {
        console.log(student.full_name);  // Or your actual rendering logic
    });
}


    function populateSelect(selectEl, items) {
        selectEl.innerHTML = '<option value="">Select</option>';
        items.forEach(i => {
            const opt = document.createElement("option");
            opt.value = i.id;
            opt.textContent = i.name || `${i.first_name} ${i.last_name}`;
            selectEl.appendChild(opt);
        });
    }

    function populateSummary(summary) {
        summaryBody.innerHTML = "";
        summary.forEach(s => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td class="px-6 py-3">${s.student_name}</td>
                <td class="px-6 py-3">${s.avg_score.toFixed(2)}</td>
                <td class="px-6 py-3">${s.status}</td>
            `;
            summaryBody.appendChild(tr);
        });
    }

    // --------------------------
    // Add / Update Marks
    // --------------------------
    async function handleAddUpdate(form, messageEl, student, subject, exam, score, comment) {
        try {
            const res = await djangoFetch("/teacher/api/add-exam-result/", {
                method: "POST",
                body: JSON.stringify({
                    student_id: student,
                    subject_id: subject,
                    exam_id: exam,
                    score,
                    comment
                }),
                headers: { "Content-Type": "application/json" }
            });

            const data = await res.json();
            if (data.success) {
                messageEl.textContent = "Marks added successfully!";
                messageEl.className = "message-box success visible";
                fetchTeacherData(); // refresh summary
                form.reset();
            } else {
                messageEl.textContent = data.error || "Failed to add marks.";
                messageEl.className = "message-box error visible";
            }
        } catch (err) {
            console.error(err);
            messageEl.textContent = "Error adding marks.";
            messageEl.className = "message-box error visible";
        }
    }

    addUpdateForm.addEventListener("submit", function (e) {
        e.preventDefault();
        handleAddUpdate(
            addUpdateForm,
            messageBox,
            studentSelect.value,
            subjectSelect.value,
            examSelect.value,
            marksInput.value,
            commentInput.value
        );
    });

    modalForm.addEventListener("submit", function (e) {
        e.preventDefault();
        handleAddUpdate(
            modalForm,
            modalMessageBox,
            modalStudentSelect.value,
            modalSubjectSelect.value,
            modalExamSelect.value,
            modalScore.value,
            modalComment.value
        );
    });

    // --------------------------
    // Modal open/close
    // --------------------------
    addExamResultBtn.addEventListener("click", () => modal.style.display = "flex");
    modalClose.addEventListener("click", () => modal.style.display = "none");
    window.addEventListener("click", e => { if (e.target === modal) modal.style.display = "none"; });

    // --------------------------
    // Refresh Data
    // --------------------------
    refreshDataBtn.addEventListener("click", fetchTeacherData);

    // Initial load
    fetchTeacherData();
});
