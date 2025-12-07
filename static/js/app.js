   // Global variable to store fetched data for all sections
        let usersData = [];
        let classesData = [];
        let subjectsData = [];
        let examsData = []; // Stores exam definitions
        let examResultsData = []; // Stores individual exam results
        let studentsData = []; // New: Stores student data
        // Predefined exam types
        const examTypes = [
            "Opener exam",
            "midterm",
            "end term"
        ];
        /**
         * Debounce function to limit how often a function is called.
         * @param {function} func - The function to debounce.
         * @param {number} delay - The delay in milliseconds.
         * @returns {function} The debounced function.
         */
        function debounce(func, delay) {
            let timeout;
            return function(...args) {
                const context = this;
                clearTimeout(timeout);
                timeout = setTimeout(() => func.apply(context, args), delay);
            };
        }
        /**
         * Displays a message in a message box.
         * @param {HTMLElement} messageBoxElement - The message box DOM element.
         * @param {string} message - The message to display.
         * @param {string} type - 'success' or 'error'.
         */
        function displayMessage(messageBoxElement, message, type) {
            messageBoxElement.textContent = message;
            messageBoxElement.className = `message-box visible ${type}`;
            setTimeout(() => {
                messageBoxElement.classList.remove('visible');
                messageBoxElement.classList.add('hidden');
            }, 3000); // Hide after 3 seconds
        }
        /**
         * Shows a custom confirmation modal.
         * @param {string} message - The message to display in the confirmation modal.
         * @param {function} callback - The function to execute if confirmed.
         */
        function showCustomConfirm(message, callback) {
            const modal = document.getElementById('customConfirmModal');
            document.getElementById('customConfirmMessage').textContent = message;
            modal.style.display = 'flex';
            const confirmBtn = document.getElementById('customConfirmOK');
            const cancelBtn = document.getElementById('customConfirmCancel');
            const closeBtn = document.getElementById('customConfirmClose');
            // Clear previous event listeners to prevent multiple calls
            confirmBtn.onclick = null;
            cancelBtn.onclick = null;
            closeBtn.onclick = null;
            confirmBtn.onclick = () => {
                modal.style.display = 'none';
                callback(true);
            };
            cancelBtn.onclick = () => {
                modal.style.display = 'none';
                callback(false);
            };
            closeBtn.onclick = () => {
                modal.style.display = 'none';
                callback(false);
            };
            // Close if clicking outside the content
            modal.onclick = (e) => {
                if (e.target === modal) {
                    modal.style.display = 'none';
                    callback(false);
                }
            };
        }
        // --- User Management Functions ---
        /**
         * Fetches users from the backend and renders them in the table.
         * This now also fetches assigned subjects for teachers.
         */
        async function fetchUsers() {
            console.log("Fetching users...");
            try {
                const response = await fetch('/api/fetch-users/');
                if (!response.ok) {
                    const errorText = await response.text();
                    console.error("Fetch Users - HTTP error response:", errorText); // Added log
                    throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
                }
                const result = await response.json();
                console.log("Fetch Users - Backend response:", result); // Added log
                if (result.success) {
                    usersData = result.users;
                    console.log("usersData after fetch:", usersData); // Log data after fetch
                    renderUsersTable(); // Render all data initially (filters applied inside)
                } else {
                    displayMessage(document.getElementById('userMessage'), result.message || 'Failed to fetch users.', 'error');
                }
            } catch (error) {
                console.error("Error fetching users:", error);
                displayMessage(document.getElementById('userMessage'), 'An error occurred while fetching users. Please check your backend.', 'error');
            }
        }
        /**
         * Renders the users table with the provided data, applying search and role filters.
         */
        function renderUsersTable() {
            const tableBody = document.getElementById('user-directory-body');
            tableBody.innerHTML = ''; // Clear existing rows
            const searchTerm = document.getElementById('userSearchInput').value.toLowerCase();
            const selectedRole = document.getElementById('userRoleFilter').value;
            const filteredUsers = usersData.filter(user => {
                const matchesSearch = (user.email && user.email.toLowerCase().includes(searchTerm)) ||
                                      (user.first_name && user.first_name.toLowerCase().includes(searchTerm)) ||
                                      (user.last_name && user.last_name.toLowerCase().includes(searchTerm));
                const matchesRole = (selectedRole === 'all' || (user.role && user.role.toLowerCase() === selectedRole));
                return matchesSearch && matchesRole;
            });
            console.log(`Rendering Users Table. Total users: ${usersData.length}, Filtered users: ${filteredUsers.length}`); // New log
            if (filteredUsers.length === 0) {
                tableBody.innerHTML = `<tr><td colspan="3" class="px-6 py-4 text-center text-gray-500">No users found matching your criteria.</td></tr>`;
                return;
            }
            filteredUsers.forEach(user => {
                const row = document.createElement('tr');
                row.className = 'hover:bg-gray-50 transition-colors duration-200';
                row.innerHTML = `
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${user.email}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm">
                        <span class="px-2 inline-flex text-xs leading-5 font-semibold rounded-full
                            ${user.role === 'admin' ? 'bg-purple-100 text-purple-800' :
                              user.role === 'teacher' ? 'bg-blue-100 text-blue-800' :
                              'bg-green-100 text-green-800'} capitalize">
                            ${user.role}
                        </span>
                    </td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm font-medium">
                        <button onclick="editUser(${user.id})" class="text-indigo-600 hover:text-indigo-900 mr-3">Edit</button>
<button onclick="deleteUser(${user.id})" class="text-red-600 hover:text-red-900">Delete</button>

                    </td>
                `;
                tableBody.appendChild(row);
            });
        }
        /**
         * Opens the user modal for adding a new user.
         */
      async function openAddUserModal() {
    const modal = document.getElementById('userModal');
    const form = document.getElementById('userForm');
    const title = document.getElementById('userModalTitle');
    const messageBox = document.getElementById('userMessage');
    const roleSelect = document.getElementById('userRole');
    const subjectsDiv = document.getElementById('userSubjectsDiv');
    const subjectsSelect = document.getElementById('userSubjectsSelect');

    // Set modal title and reset form
    title.textContent = 'Add New User';
    form.reset();
    document.getElementById('userId').value = '';
    document.getElementById('userPassword').required = true;
    messageBox.classList.add('hidden');

    // Hide student-specific fields
    const studentFields = ['userDOBDiv', 'userGenderDiv', 'userClassDiv', 'userParentEmailDiv'];
    studentFields.forEach(id => document.getElementById(id).classList.add('hidden'));
    document.getElementById('userClassSelect').removeAttribute('required');
    document.getElementById('userDOB').removeAttribute('required');
    document.getElementById('userGender').removeAttribute('required');
    document.getElementById('userParentEmail').removeAttribute('required');

    // Show/hide teacher subjects based on role
    roleSelect.value = ''; // reset role
    subjectsDiv.classList.add('hidden');
    subjectsSelect.innerHTML = ''; // clear options
    subjectsSelect.removeAttribute('required');

    // Populate classes and subjects
    await populateClassesForUserModal();
    await populateSubjectsForTeacherModal();

    // When role changes, toggle subjects div
    roleSelect.addEventListener('change', () => {
        if (roleSelect.value === 'teacher') {
            subjectsDiv.classList.remove('hidden');
            subjectsSelect.setAttribute('required', true);
        } else {
            subjectsDiv.classList.add('hidden');
            subjectsSelect.removeAttribute('required');
        }
    });

    modal.style.display = 'flex';
    console.log("User modal opened for adding.");
}

     /**
 * Opens the user modal for editing an existing user.
 * @param {number|string} userId - The ID of the user to edit.
 */
async function editUser(userId) {
    console.log("Attempting to edit user with ID:", userId);

    // Normalize usersData to always have user_id
    const normalizedUsers = usersData.map(u => ({ ...u, user_id: u.id ?? u.user_id }));
    const user = normalizedUsers.find(u => u.user_id == userId);

    if (!user) {
        displayMessage(document.getElementById('userMessage'), 'User not found for editing.', 'error');
        console.error('User not found in usersData for ID:', userId);
        return;
    }
    console.log("Found user data for editing:", user);

    const modal = document.getElementById('userModal');
    const title = document.getElementById('userModalTitle');
    const messageBox = document.getElementById('userMessage');

    title.textContent = 'Edit User';
    messageBox.classList.add('hidden');

    // Populate form fields
    document.getElementById('userId').value = user.user_id; // critical: must always match backend expected name
    document.getElementById('userFirstName').value = user.first_name || '';
    document.getElementById('userLastName').value = user.last_name || '';
    document.getElementById('userEmail').value = user.email || '';
    document.getElementById('userPassword').value = '';
    document.getElementById('userPassword').required = false;
    document.getElementById('userRole').value = user.role || '';

    const isStudent = user.role === 'student';
    const isTeacher = user.role === 'teacher';

    // Toggle visibility of student/teacher fields
    document.getElementById('userDOBDiv').classList.toggle('hidden', !isStudent);
    document.getElementById('userGenderDiv').classList.toggle('hidden', !isStudent);
    document.getElementById('userClassDiv').classList.toggle('hidden', !isStudent);
    document.getElementById('userParentEmailDiv').classList.toggle('hidden', !isStudent);
    document.getElementById('userSubjectsDiv').classList.toggle('hidden', !isTeacher);

    // Populate student fields
    if (isStudent) {
        ['userDOB', 'userGender', 'userClassSelect', 'userParentEmail'].forEach(id => {
            document.getElementById(id).setAttribute('required', 'required');
        });
        document.getElementById('userDOB').value = user.date_of_birth || '';
        document.getElementById('userGender').value = user.gender || '';
        document.getElementById('userParentEmail').value = user.parent_email || '';
        await populateClassesForUserModal(user.class_id);
    } else {
        ['userDOB', 'userGender', 'userClassSelect', 'userParentEmail'].forEach(id => {
            document.getElementById(id).removeAttribute('required');
            document.getElementById(id).value = '';
        });
        await populateClassesForUserModal();
    }

    // Populate teacher fields
    if (isTeacher) {
        await populateSubjectsForTeacherModal(user.subjects || []);
    } else {
        document.getElementById('userSubjectsSelect').innerHTML = '';
    }

    modal.style.display = 'flex';
    console.log("User modal opened for editing user ID:", userId);
}

async function handleUserFormSubmit(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);

    // Convert FormData to object
    const formDataObj = Object.fromEntries(formData.entries());
    const role = formDataObj.role;

    // Remove irrelevant fields
    if (role !== 'student') {
        delete formDataObj.date_of_birth;
        delete formDataObj.gender;
        delete formDataObj.class_id;
        delete formDataObj.parent_email;
    }
    if (role !== 'teacher') {
        delete formDataObj.assigned_subject;
    }

    // Generate username if missing
    if (!formDataObj.username && formDataObj.first_name && formDataObj.last_name) {
        formDataObj.username = `${formDataObj.first_name} ${formDataObj.last_name}`;
    }

    // For teachers, ensure subjects is an array
// For teachers: assigned_subject may return multiple values from a <select multiple>
// For teachers, ensure assigned_subject is an array
// TEMPORARY TEST CODE: REMOVE AFTER TESTING
// app.js (Modified Snippet for Object Payload)
// app.js (Final Fix for Django ManyToMany Creation)

// In app.js (Final structural test)

// For teachers: collect all selected subjects
if (role === 'teacher') {
    const subjects = formData.getAll('assigned_subject');

    if (subjects.length === 0) {
        displayMessage(document.getElementById('userMessage'),
            'Please assign at least one subject to the teacher.',
            'error'
        );
        return; // Stop submission
    }

    formDataObj.assigned_subjects = subjects.map(Number);

    delete formDataObj.assigned_subject;
}








    // Determine if this is add or update
    const isUpdate = formDataObj.user_id && formDataObj.user_id.trim() !== "";
    let url = isUpdate ? '/api/update-user/' : '/api/add-user/';

    // For updates, backend expects 'id', not 'user_id'
    if (isUpdate) {
        formDataObj.id = formDataObj.user_id;
        delete formDataObj.user_id;
    }

    console.log(isUpdate ? "Updating user:" : "Adding user:", formDataObj);

    try {
        const res = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(formDataObj)
        });
        const data = await res.json();
        console.log("Backend response:", data);

        if (data.success) {
            displayMessage(document.getElementById('userMessage'), data.message, 'success');
        } else {
            displayMessage(document.getElementById('userMessage'), data.message || 'Error', 'error');
        }

        // Refresh users list
        fetchUsers();
    } catch (error) {
        console.error("Error submitting user form:", error);
        displayMessage(document.getElementById('userMessage'), 'An unexpected error occurred. Check console.', 'error');
    }
}







        /**
         * Deletes a user after confirmation.
         * @param {number} userId - The ID of the user to delete.
         */
        async function deleteUser(userId) {
            showCustomConfirm('Are you sure you want to delete this user? This action cannot be undone.', async (confirmed) => {
                if (!confirmed) {
                    console.log("User deletion cancelled.");
                    return;
                }
                console.log("Attempting to delete user ID:", userId);
                try {
                    const formData = new FormData();
                    formData.append('id', userId); // Backend expects 'id'
                    const response = await fetch('/api/delete-user/', {
                        method: 'POST',
                        body: formData
                    });
                    const responseText = await response.text();
                    console.log("Delete User - Raw Backend response text:", responseText);
                    if (!response.ok) {
                        console.error("Delete User - HTTP error status:", response.status);
                        throw new Error(`HTTP error! status: ${response.status}. Response: ${responseText}`);
                    }
                    let result;
                    try {
                        result = JSON.parse(responseText);
                    } catch (jsonError) {
                        console.error("Delete User - JSON parsing error:", jsonError);
                        throw new Error(`Failed to parse JSON response. Raw response: ${responseText}`);
                    }
                    console.log("Delete User - Parsed Backend response:", result); // Added log
                    if (result.success) {
                        displayMessage(document.getElementById('userMessage'), result.message, 'success');
                        fetchUsers(); // Refresh user list
                        // If a student user was deleted, also refresh student list (assuming cascade delete in DB)
                        fetchStudents();
                    } else {
                        console.error("Delete User - Backend reported error:", result.message);
                        displayMessage(document.getElementById('userMessage'), result.message || 'Failed to delete user.', 'error');
                    }
                } catch (error) {
                    console.error("Error deleting user:", error);
                    displayMessage(document.getElementById('userMessage'), 'An error occurred while deleting user. Please try again. Check console for details.', 'error');
                }
            });
        }
        // --- Class Management Functions ---
        async function fetchClasses() {
            console.log("Fetching classes...");
            try {
                const response = await fetch('/api/fetch-classes/');
                if (!response.ok) {
                    const errorText = await response.text();
                    console.error("Fetch Classes - HTTP error response:", errorText); // Added log
                    throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
                }
                const result = await response.json();
                console.log("Fetch Classes - Backend response:", result); // Added log
                if (result.success) {
                    classesData = result.classes;
                    console.log("classesData after fetch:", classesData); // Log data after fetch
                    renderClassesTable();
                } else {
                    displayMessage(document.getElementById('classMessage'), result.message || 'Failed to fetch classes.', 'error');
                }
            } catch (error) {
                console.error("Error fetching classes:", error);
                displayMessage(document.getElementById('classMessage'), 'An error occurred while fetching classes. Please check your backend.', 'error');
            }
        }

        const userRoleSelect = document.getElementById('userRole');

userRoleSelect.addEventListener('change', () => {
    const role = userRoleSelect.value;

    if (role === 'student') {
        document.getElementById('userDOBDiv').style.display = 'block';
        document.getElementById('userGenderDiv').style.display = 'block';
        document.getElementById('userClassDiv').style.display = 'block';
        document.getElementById('userParentEmailDiv').style.display = 'block';
    } else {
        document.getElementById('userDOBDiv').style.display = 'none';
        document.getElementById('userGenderDiv').style.display = 'none';
        document.getElementById('userClassDiv').style.display = 'none';
        document.getElementById('userParentEmailDiv').style.display = 'none';
    }

    if (role === 'teacher') {
        document.getElementById('userSubjectsDiv').style.display = 'block';
    } else {
        document.getElementById('userSubjectsDiv').style.display = 'none';
    }
});

        /**
         * Renders the classes table with the provided data, applying a search filter.
         */
        function renderClassesTable() {
            const tableBody = document.getElementById('class-directory-body');
            tableBody.innerHTML = '';
            const searchTerm = document.getElementById('classSearchInput').value.toLowerCase();
            const filteredClasses = classesData.filter(cls => {
                return (cls.class_name && cls.class_name.toLowerCase().includes(searchTerm));
            });
            console.log(`Rendering Classes Table. Total classes: ${classesData.length}, Filtered classes: ${filteredClasses.length}`); // New log
            if (filteredClasses.length === 0) {
                tableBody.innerHTML = `<tr><td colspan="2" class="px-6 py-4 text-center text-gray-500">No classes found matching your criteria.</td></tr>`;
                return;
            }
            filteredClasses.forEach(cls => {
                const row = document.createElement('tr');
                row.className = 'hover:bg-gray-50 transition-colors duration-200';
                row.innerHTML = `
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${cls.class_name}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm font-medium">
                        <button onclick="editClass(${cls.class_id})" class="text-indigo-600 hover:text-indigo-900 mr-3">Edit</button>
                        <button onclick="deleteClass(${cls.class_id})" class="text-red-600 hover:text-red-900">Delete</button>
                    </td>
                `;
                tableBody.appendChild(row);
            });
        }
        function openAddClassModal() {
            const modal = document.getElementById('classModal');
            const form = document.getElementById('classForm');
            const title = document.getElementById('classModalTitle');
            const messageBox = document.getElementById('classMessage');
            title.textContent = 'Add New Class';
            form.reset();
            document.getElementById('classId').value = '';
            messageBox.classList.add('hidden');
            modal.style.display = 'flex';
            console.log("Class modal opened for adding.");
        }
        function editClass(classId) {
            const cls = classesData.find(c => c.class_id == classId);
            if (!cls) {
                displayMessage(document.getElementById('classMessage'), 'Class not found for editing.', 'error');
                console.error('Class not found in classesData for ID:', classId);
                return;
            }
            const modal = document.getElementById('classModal');
            const form = document = document.getElementById('classForm');
            const title = document.getElementById('classModalTitle');
            const messageBox = document.getElementById('classMessage');
            title.textContent = 'Edit Class';
            document.getElementById('classId').value = cls.class_id;
            document.getElementById('className').value = cls.class_name;
            messageBox.classList.add('hidden');
            modal.style.display = 'flex';
            console.log("Class modal opened for editing class ID:", classId);
        }
        async function handleClassFormSubmit(event) {
            event.preventDefault();
            const form = event.target;
            const formData = new FormData(form);
            const classId = document.getElementById('classId').value;
            const messageBox = document.getElementById('classMessage');
            messageBox.classList.add('hidden');
            let url = '';
            if (classId) {
                url = '/api/update-class/';
                formData.append('class_id', classId);
            } else {
                url = '/api/add-class/';
            }
            try {
                const response = await fetch(url, {
                    method: 'POST',
                    body: formData
                });
                if (!response.ok) {
                    const errorText = await response.text();
                    console.error("Class Form Submit - HTTP error response:", errorText); // Added log
                    throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
                }
                const result = await response.json();
                console.log("Class Form Submit - Backend response:", result); // Added log
                if (result.success) {
                    displayMessage(messageBox, result.message, 'success');
                    form.reset();
                    document.getElementById('classModal').style.display = 'none';
                    fetchClasses();
                    // Also refresh student list as class data might affect it
                    fetchStudents();
                } else {
                    displayMessage(messageBox, result.message || 'Operation failed.', 'error');
                }
            } catch (error) {
                console.error("Error submitting class form:", error);
                displayMessage(messageBox, 'An error occurred. Please try again.', 'error');
            }
        }
        async function deleteClass(classId) {
            const messageBox = document.getElementById('classMessage'); // Get message box for this section
            showCustomConfirm('Are you sure you want to delete this class? This will also affect students linked to this class.', async (confirmed) => {
                if (!confirmed) {
                    return;
                }
                try {
                    const formData = new FormData();
                    formData.append('class_id', classId);
                    const response = await fetch('/api/delete-class/', {
                        method: 'POST',
                        body: formData
                    });
                    if (!response.ok) {
                        const errorText = await response.text();
                        console.error("Delete Class - HTTP error response:", errorText); // Added log
                        throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
                    }
                    const result = await response.json();
                    console.log("Delete Class - Backend response:", result); // Added log
                    if (result.success) {
                        displayMessage(messageBox, result.message, 'success');
                        fetchClasses();
                        // Also refresh student list as class data might affect it
                        fetchStudents();
                    } else {
                        displayMessage(messageBox, result.message || 'Failed to delete class.', 'error');
                    }
                } catch (error) {
                    console.error("Error deleting class:", error);
                    displayMessage(document.getElementById('classMessage'), 'An error occurred while deleting class. Please try again.', 'error');
                }
            });
        }
        // --- Subject Management Functions ---
        async function fetchSubjects() {
            console.log("Fetching subjects...");
            try {
                const response = await fetch('/api/fetch-subjects/');
                if (!response.ok) {
                    const errorText = await response.text();
                    console.error("Fetch Subjects - HTTP error response:", errorText); // Added log
                    throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
                }
                const result = await response.json();
                console.log("Fetch Subjects - Backend response:", result); // Added log
                if (result.success) {
                    subjectsData = result.subjects;
                    console.log("subjectsData after fetch:", subjectsData); // Log data after fetch
                    renderSubjectsTable();
                } else {
                    displayMessage(document.getElementById('subjectMessage'), result.message || 'Failed to fetch subjects.', 'error');
                }
            } catch (error) {
                console.error("Error fetching subjects:", error);
                displayMessage(document.getElementById('subjectMessage'), 'An error occurred while fetching subjects. Please check your backend.', 'error');
            }
        }
        /**
         * Renders the subjects table with the provided data, applying a search filter.
         */
        function renderSubjectsTable() {
            const tableBody = document.getElementById('subject-directory-body');
            tableBody.innerHTML = '';
            const searchTerm = document.getElementById('subjectSearchInput').value.toLowerCase();
            const filteredSubjects = subjectsData.filter(subject => {
                return (subject.subject_name && subject.subject_name.toLowerCase().includes(searchTerm));
            });
            console.log(`Rendering Subjects Table. Total subjects: ${subjectsData.length}, Filtered subjects: ${filteredSubjects.length}`); // New log
            if (filteredSubjects.length === 0) {
                tableBody.innerHTML = `<tr><td colspan="2" class="px-6 py-4 text-center text-gray-500">No subjects found matching your criteria.</td></tr>`;
                return;
            }
            filteredSubjects.forEach(subject => {
                const row = document.createElement('tr');
                row.className = 'hover:bg-gray-50 transition-colors duration-200';
                row.innerHTML = `
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${subject.subject_name}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm font-medium">
                        <button onclick="editSubject(${subject.subject_id})" class="text-indigo-600 hover:text-indigo-900 mr-3">Edit</button>
                        <button onclick="deleteSubject(${subject.subject_id})" class="text-red-600 hover:text-red-900">Delete</button>
                    </td>
                `;
                tableBody.appendChild(row);
            });
        }
        function openAddSubjectModal() {
            const modal = document.getElementById('subjectModal');
            const form = document.getElementById('subjectForm');
            const title = document.getElementById('subjectModalTitle');
            const messageBox = document.getElementById('subjectMessage');
            title.textContent = 'Add New Subject';
            form.reset();
            document.getElementById('subjectId').value = '';
            messageBox.classList.add('hidden');
            modal.style.display = 'flex';
            console.log("Subject modal opened for adding.");
        }
        function editSubject(subjectId) {
            const subject = subjectsData.find(s => s.subject_id == subjectId);
            if (!subject) {
                displayMessage(document.getElementById('subjectMessage'), 'Subject not found for editing.', 'error');
                console.error('Subject not found in subjectsData for ID:', subjectId);
                return;
            }
            const modal = document.getElementById('subjectModal');
            const form = document.getElementById('subjectForm');
            const title = document.getElementById('subjectModalTitle');
            const messageBox = document.getElementById('subjectMessage');
            title.textContent = 'Edit Subject';
            document.getElementById('subjectId').value = subject.subject_id;
            document.getElementById('subjectName').value = subject.subject_name;
            messageBox.classList.add('hidden');
            modal.style.display = 'flex';
            console.log("Subject modal opened for editing subject ID:", subjectId);
        }
        async function handleSubjectFormSubmit(event) {
            event.preventDefault();
            const form = event.target;
            const formData = new FormData(form);
            const subjectId = document.getElementById('subjectId').value;
            const messageBox = document.getElementById('subjectMessage');
            messageBox.classList.add('hidden');
            let url = '';
            if (subjectId) {
                url = '/api/update-subject/';
                formData.append('subject_id', subjectId);
            } else {
                url = '/api/add-subject/';
            }
            try {
                const response = await fetch(url, {
                    method: 'POST',
                    body: formData
                });
                if (!response.ok) {
                    const errorText = await response.text();
                    console.error("Subject Form Submit - HTTP error response:", errorText); // Added log
                    throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
                }
                const result = await response.json();
                console.log("Subject Form Submit - Backend response:", result); // Added log
                if (result.success) {
                    displayMessage(messageBox, result.message, 'success');
                    form.reset();
                    document.getElementById('subjectModal').style.display = 'none';
                    fetchSubjects();
                    // Also refresh exams and exam results as subject data might affect them
                    fetchExams();
                    fetchExamResults();
                } else {
                    displayMessage(messageBox, result.message || 'Operation failed.', 'error');
                }
            } catch (error) {
                console.error("Error submitting subject form:", error);
                displayMessage(messageBox, 'An error occurred. Please try again.', 'error');
            }
        }
        async function deleteSubject(subjectId) {
            const messageBox = document.getElementById('subjectMessage'); // Get message box for this section
            showCustomConfirm('Are you sure you want to delete this subject? This will also affect exams and results linked to this subject.', async (confirmed) => {
                if (!confirmed) {
                    console.log("Subject deletion cancelled.");
                    return;
                }
                console.log("Attempting to delete subject ID:", subjectId);
                try {
                    const formData = new FormData();
                    formData.append('subject_id', subjectId);
                    const response = await fetch('/api/delete-subject/', {
                        method: 'POST',
                        body: formData
                    });
                    const responseText = await response.text();
                    console.log("Delete Subject - Raw Backend response text:", responseText);
                    if (!response.ok) {
                        console.error("Delete Subject - HTTP error status:", response.status);
                        throw new Error(`HTTP error! status: ${response.status}. Response: ${responseText}`);
                    }
                    let result;
                    try {
                        result = JSON.parse(responseText);
                    } catch (jsonError) {
                        console.error("Delete Subject - JSON parsing error:", jsonError);
                        throw new Error(`Failed to parse JSON response. Raw response: ${responseText}`);
                    }
                    console.log("Delete Subject - Parsed Backend response:", result); // Added log
                    if (result.success) {
                        displayMessage(messageBox, result.message, 'success');
                        fetchSubjects(); // Refresh subject list
                        // Also refresh exams and exam results as subject data might affect them
                        fetchExams();
                        fetchExamResults();
                    } else {
                        console.error("Delete Subject - Backend reported error:", result.message);
                        displayMessage(messageBox, result.message || 'Failed to delete subject.', 'error');
                    }
                } catch (error) {
                    console.error("Error deleting subject:", error);
                    displayMessage(messageBox, 'An error occurred while deleting subject. Please try again. Check console for details.', 'error');
                }
            });
        }
        // --- Exam Management Functions ---
        async function fetchExams() {
            console.log("Fetching exams...");
            try {
                const response = await fetch('/api/fetch-exams/');
                if (!response.ok) {
                    const errorText = await response.text();
                    console.error("Fetch Exams - HTTP error response:", errorText); // Added log
                    throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
                }
                const result = await response.json();
                console.log("Fetch Exams - Backend response:", result); // Added log
                if (result.success) {
                    examsData = result.exams;
                    console.log("examsData after fetch:", examsData); // Log data after fetch
                    renderExamsTable(); // Render with filters
                } else {
                    displayMessage(document.getElementById('examMessage'), result.message || 'Failed to fetch exams.', 'error');
                }
            } catch (error) {
                console.error("Error fetching exams:", error);
                displayMessage(document.getElementById('examMessage'), 'An error occurred while fetching exams. Please check your backend.', 'error');
            }
        }
        /**
         * Renders the exams table with the provided data, applying subject and exam type filters.
         */
        function renderExamsTable() {
            const tableBody = document.getElementById('exam-directory-body');
            tableBody.innerHTML = '';
            const selectedSubject = document.getElementById('examSubjectFilter').value;
            const selectedExamType = document.getElementById('examTypeFilter').value;
            const filteredExams = examsData.filter(exam => {
                const matchesSubject = (selectedSubject === 'all' || (exam.subject_id && exam.subject_id == selectedSubject));
                const matchesExamType = (selectedExamType === 'all' || (exam.exam_type && exam.exam_type.toLowerCase() === selectedExamType.toLowerCase()));

                return matchesSubject && matchesExamType;
            });
            console.log(`Rendering Exams Table. Total exams: ${examsData.length}, Filtered exams: ${filteredExams.length}`); // New log
            if (filteredExams.length === 0) {
                tableBody.innerHTML = `<tr><td colspan="4" class="px-6 py-4 text-center text-gray-500">No exams found matching your criteria.</td></tr>`;
                return;
            }
            filteredExams.forEach(exam => {
                const row = document.createElement('tr');
                row.className = 'hover:bg-gray-50 transition-colors duration-200';
                row.innerHTML = `
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${exam.subject_name}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${exam.exam_name}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${exam.exam_date}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm font-medium">
                        <button onclick="editExam(${exam.exam_id})" class="text-indigo-600 hover:text-indigo-900 mr-3">Edit</button>
                        <button onclick="deleteExam(${exam.exam_id})" class="text-red-600 hover:text-red-900">Delete</button>
                    </td>
                `;
                tableBody.appendChild(row);
            });
        }
        async function openAddExamModal() {
            const modal = document.getElementById('examModal');
            const form = document.getElementById('examForm');
            const title = document.getElementById('examModalTitle');
            const messageBox = document.getElementById('examMessage');
            title.textContent = 'Add New Exam';
            form.reset();
            document.getElementById('examId').value = ''; // Clear hidden ID (now for primary key)
            messageBox.classList.add('hidden');
            // Populate subject dropdown
            await populateSubjectDropdown('examSubjectSelect');
            // Populate exam type dropdown
            populateExamTypeDropdown('examType');
            modal.style.display = 'flex';
            console.log("Exam modal opened for adding.");
        }
        async function editExam(examId) { // Now expects a numeric examId (primary key)
            // Find the exam using the actual exam_id.
            const exam = examsData.find(e => e.exam_id == examId);
            if (!exam) {
                displayMessage(document.getElementById('examMessage'), 'Exam not found for editing.', 'error');
                console.error('Exam not found in examsData for ID:', examId);
                return;
            }
            const modal = document.getElementById('examModal');
            const form = document.getElementById('examForm');
            const title = document.getElementById('examModalTitle');
            const messageBox = document.getElementById('examMessage');
            title.textContent = 'Edit Exam';
            document.getElementById('examId').value = exam.exam_id; // Set the actual primary key
            document.getElementById('examDate').value = exam.exam_date;
            messageBox.classList.add('hidden');
            // Populate and pre-select subject dropdown
            await populateSubjectDropdown('examSubjectSelect');
            document.getElementById('examSubjectSelect').value = exam.subject_id;

            // Now populate and pre-select exam type dropdown
            populateExamTypeDropdown('examType', exam.exam_name); // Assuming exam_name stores the exam type
            modal.style.display = 'flex';
            console.log("Exam modal opened for editing exam ID:", examId);
        }
        async function handleExamFormSubmit(event) {
            event.preventDefault();
            const form = event.target;
            // Ensure the hidden input's ID is 'examId' and its name is 'exam_id'
            const examId = document.getElementById('examId').value;
            const messageBox = document.getElementById('examMessage');
            const formData = new FormData(form);
            console.log("Exam Form Data being sent:");
            for (let pair of formData.entries()) {
                console.log(pair[0] + ': ' + pair[1]);
            }
            messageBox.classList.add('hidden');
            let url = '';
            if (examId) { // Editing existing exam
                url = '/api/update-exam/';
                // Pass the actual primary key to the backend for update.
                formData.append('exam_id', examId); // Ensure 'exam_id' is used here
                console.log("Sending data to /api/update-exam/ with exam_id:", examId);
            } else { // Adding new exam
                url = '/api/add-exam/';
                console.log("Sending data to /api/add-exam/");
            }
            try {
                const response = await fetch(url, {
                    method: 'POST',
                    body: formData
                });
                if (!response.ok) {
                    const errorText = await response.text();
                    console.error("Exam Form Submit - HTTP error response:", errorText); // Added log
                    throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
                }
                const result = await response.json();
                console.log("Exam Form Submit - Backend response:", result); // Added log
                if (result.success) {
                    displayMessage(messageBox, result.message, 'success');
                    form.reset();
                    document.getElementById('examModal').style.display = 'none';
                    fetchExams();
                    // Also refresh exam results as exam data might affect them
                    fetchExamResults();
                } else {
                    displayMessage(messageBox, result.message || 'Operation failed.', 'error');
                }
            } catch (error) {
                console.error("Error submitting exam form:", error);
                displayMessage(messageBox, 'An error occurred. Please try again.', 'error');
            }
        }
        async function deleteExam(examId) { // Now expects a numeric examId (primary key)
            const messageBox = document.getElementById('examMessage'); // Get message box for this section
            showCustomConfirm('Are you sure you want to delete this exam? This will also affect exam results linked to this exam.', async (confirmed) => {
                if (!confirmed) {
                    console.log("Exam deletion cancelled.");
                    return;
                }
                console.log("Attempting to delete exam ID:", examId);
                try {
                    const formData = new FormData();
                    // Pass the actual primary key to the backend for deletion.
                    formData.append('exam_id', examId); // Ensure 'exam_id' is used here
                    const response = await fetch('/api/delete-exam/', {
                        method: 'POST',
                        body: formData
                    });
                    const responseText = await response.text();
                    console.log("Delete Exam - Raw Backend response text:", responseText);
                    if (!response.ok) {
                        console.error("Delete Exam - HTTP error status:", response.status);
                        throw new Error(`HTTP error! status: ${response.status}. Response: ${responseText}`);
                    }
                    let result;
                    try {
                        result = JSON.parse(responseText);
                    } catch (jsonError) {
                        console.error("Delete Exam - JSON parsing error:", jsonError);
                        throw new Error(`Failed to parse JSON response. Raw response: ${responseText}`);
                    }
                    console.log("Delete Exam - Parsed Backend response:", result); // Added log
                    if (result.success) {
                        displayMessage(messageBox, result.message, 'success');
                        fetchExams();
                        // Also refresh exam results as exam data might affect them
                        fetchExamResults();
                    } else {
                        console.error("Delete Exam - Backend reported error:", result.message);
                        displayMessage(messageBox, result.message || 'Failed to delete exam.', 'error');
                    }
                } catch (error) {
                    console.error("Error deleting exam:", error);
                    displayMessage(messageBox, 'An error occurred while deleting exam. Please try again.', 'error');
                }
            });
        }
        // --- Exam Result Management Functions ---
        async function fetchExamResults() {
            console.log("Fetching exam results...");
            try {
                const response = await fetch('/api/fetch-exam-results/');
                if (!response.ok) {
                    const errorText = await response.text();
                    console.error("Fetch Exam Results - HTTP error response:", errorText); // Added log
                    throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
                }
                const result = await response.json();
                console.log("Fetch Exam Results - Backend response:", result); // Added log
                if (result.success) {
                    examResultsData = result.exam_results;
                    console.log("examResultsData after fetch:", examResultsData); // Log data after fetch
                    renderExamResultsTable(); // Render with filters
                } else {
                    displayMessage(document.getElementById('examResultMessage'), result.message || 'Failed to fetch exam results.', 'error');
                }
            } catch (error) {
                console.error("Error fetching exam results:", error);
                displayMessage(document.getElementById('examResultMessage'), 'An error occurred while fetching exam results. Please check your backend.', 'error');
            }
        }
        /**
         * Renders the exam results table with the provided data, applying subject and exam type filters.
         */
        function renderExamResultsTable() {
            const tableBody = document.getElementById('exam-result-directory-body');
            tableBody.innerHTML = '';
            const selectedSubject = document.getElementById('examResultSubjectFilter').value;
            const selectedExamType = document.getElementById('examResultExamTypeFilter').value;
            const filteredResults = examResultsData.filter(result => {
                const matchesSubject = (selectedSubject === 'all' || (result.subject_id && result.subject_id == selectedSubject));
                const matchesExamType = (selectedExamType === 'all' || (result.exam_name && result.exam_name.toLowerCase() === selectedExamType.toLowerCase()));
                return matchesSubject && matchesExamType;
            });
            console.log(`Rendering Exam Results Table. Total results: ${examResultsData.length}, Filtered results: ${filteredResults.length}`); // New log
            if (filteredResults.length === 0) {
                tableBody.innerHTML = `<tr><td colspan="6" class="px-6 py-4 text-center text-gray-500">No exam results found matching your criteria.</td></tr>`;
                return;
            }
            filteredResults.forEach(result => {
                const row = document.createElement('tr');
                row.className = 'hover:bg-gray-50 transition-colors duration-200';
                row.innerHTML = `
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${result.student_name}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${result.subject_name}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${result.exam_name}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${result.score}%</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${result.exam_date}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm font-medium">
                        <button onclick="editExamResult(${result.result_id})" class="text-indigo-600 hover:text-indigo-900 mr-3">Edit</button>
                        <button onclick="deleteExamResult(${result.result_id})" class="text-red-600 hover:text-red-900">Delete</button>
                    </td>
                `;
                tableBody.appendChild(row);
            });
        }
        async function openAddExamResultModal() {
            const modal = document.getElementById('examResultModal');
            const form = document.getElementById('examResultForm');
            const title = document.getElementById('examResultModalTitle');
            const messageBox = document.getElementById('examResultMessage');
            title.textContent = 'Add New Exam Result';
            form.reset();
            document.getElementById('examResultId').value = ''; // Clear hidden ID
            document.getElementById('resultIsReleased').checked = false; // Default to not released
            messageBox.classList.add('hidden');
            // Populate dropdowns
            await Promise.all([
                populateStudentDropdown('resultStudentSelect'),
                populateSubjectDropdown('resultSubjectSelect'),
                fetchExams() // Ensure examsData is up-to-date
            ]);

            // Initial populate of exam dropdown based on current selections
            populateExamDropdown('resultExamSelect', document.getElementById('resultSubjectSelect').value);
            modal.style.display = 'flex';
            console.log("Exam Result modal opened for adding.");
        }
        async function editExamResult(resultId) {
            const result = examResultsData.find(r => r.result_id == resultId);
            if (!result) {
                displayMessage(document.getElementById('examResultMessage'), 'Exam result not found for editing.', 'error');
                console.error('Exam result not found in examResultsData for ID:', resultId);
                return;
            }
            console.log("Editing Exam Result:", result); // Added log: entire result object
            console.log("Target Exam ID:", result.exam_id, "Type:", typeof result.exam_id); // Added log with type
            console.log("Target Subject ID:", result.subject_id, "Type:", typeof result.subject_id); // Added log with type
            const modal = document.getElementById('examResultModal');
            const form = document.getElementById('examResultForm');
            const title = document.getElementById('examResultModalTitle');
            const messageBox = document.getElementById('examResultMessage');
            title.textContent = 'Edit Exam Result';
            document.getElementById('examResultId').value = result.result_id;
            document.getElementById('resultScore').value = result.score;
            document.getElementById('resultIsReleased').checked = result.is_released == 1;
            messageBox.classList.add('hidden');
            // Populate and pre-select dropdowns
            await Promise.all([
                populateStudentDropdown('resultStudentSelect'),
                populateSubjectDropdown('resultSubjectSelect'),
                fetchExams() // Ensure examsData is up-to-date
            ]);
            console.log("Exams Data after fetch:", examsData); // Added log
            document.getElementById('resultStudentSelect').value = result.student_id;
            // Set subject dropdown value first
            document.getElementById('resultSubjectSelect').value = result.subject_id;

            // Now populate exam dropdown based on the *just set* subject value
            // This ensures populateExamDropdown has the correct subject_id to filter by
            populateExamDropdown('resultExamSelect', result.subject_id);

            // Verify if the option exists before setting the value
            const examSelectElement = document.getElementById('resultExamSelect');
            const currentDropdownOptions = Array.from(examSelectElement.options).map(opt => ({ value: opt.value, text: opt.textContent }));
            console.log("Dropdown options after population:", currentDropdownOptions); // New log

            const optionExists = currentDropdownOptions.some(option => {
                console.log(`Comparing option.value (${option.value}, Type: ${typeof option.value}) with result.exam_id (${result.exam_id}, Type: ${typeof result.exam_id})`); // New detailed log
                return option.value == result.exam_id;
            });
            console.log(`Attempting to set resultExamSelect.value to ${result.exam_id}. Option exists: ${optionExists}`); // Added log
            if (optionExists) {
                // Explicitly cast to string for assignment, though == should handle it for comparison
                examSelectElement.value = String(result.exam_id);
            } else {
                console.warn(`Option with exam_id ${result.exam_id} not found in dropdown for subject ${result.subject_id}.`);
                examSelectElement.value = ''; // Clear selection if the exam isn't found
            }
            modal.style.display = 'flex';
            console.log("Exam Result modal opened for editing result ID:", resultId);
        }
async function handleExamResultFormSubmit(event) {
    event.preventDefault();

    const form = event.target;
    const resultId = document.getElementById('examResultId').value;
    const messageBox = document.getElementById('examResultMessage');

    // Prepare payload
    const payload = {
        result_id: resultId || null,
        student_id: document.getElementById('resultStudentSelect').value,
        subject_id: document.getElementById('resultSubjectSelect').value,
        exam_id: document.getElementById('resultExamSelect').value,
        score: document.getElementById('resultScore').value,
        is_released: document.getElementById('resultIsReleased').checked
    };

    console.log("Exam Result Form Data:", payload);
    messageBox.classList.add('hidden');

    let url = resultId ? '/api/update-exam-result/' : '/api/add-exam-result/';

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        if (!response.ok) {
            const errorText = await response.text();
            console.error("Exam Result Form Submit - HTTP error response:", errorText);
            throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
        }

        const result = await response.json();
        console.log("Exam Result Form Submit - Backend response:", result);

        if (result.success) {
            displayMessage(messageBox, result.message, 'success');
            form.reset();
            document.getElementById('examResultId').value = '';
            fetchExamResults();
        } else {
            displayMessage(messageBox, result.message || 'Operation failed.', 'error');
        }
    } catch (error) {
        console.error("Error submitting exam result form:", error);
        displayMessage(messageBox, 'An error occurred. Please try again.', 'error');
    }
}

        async function deleteExamResult(resultId) {
            const messageBox = document.getElementById('examResultMessage'); // Get message box for this section
            showCustomConfirm('Are you sure you want to delete this exam result?', async (confirmed) => {
                if (!confirmed) {
                    console.log("Exam Result deletion cancelled.");
                    return;
                }
                console.log("Attempting to delete exam result ID:", resultId);
                try {
                    const formData = new FormData();
                    formData.append('result_id', resultId);
                    const response = await fetch('/api/delete-exam-result/', {
                        method: 'POST',
                        body: formData
                    });
                    if (!response.ok) {
                        const errorText = await response.text();
                        console.error("Delete Exam Result - HTTP error response:", errorText); // Added log
                        throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
                    }
                    const result = await response.json();
                    console.log("Delete Exam Result - Parsed Backend response:", result); // Added log
                    if (result.success) {
                        displayMessage(messageBox, result.message, 'success');
                        fetchExamResults();
                    } else {
                        console.error("Delete Exam Result - Backend reported error:", result.message);
                        displayMessage(messageBox, result.message || 'Failed to delete exam result.', 'error');
                    }
                } catch (error) {
                    console.error("Error deleting exam result:", error);
                    displayMessage(messageBox, 'An error occurred while deleting exam result. Please try again.', 'error');
                }
            });
        }
        // --- Student Management Functions ---
        async function fetchStudents() {
            console.log("Fetching students...");
            try {
                const response = await fetch('/api/fetch-students/');
                if (!response.ok) {
                    const errorText = await response.text();
                    console.error("Fetch Students - HTTP error response:", errorText); // Added log
                    throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
                }
                const result = await response.json();
                console.log("Fetch Students - Backend response:", result); // Added log
                if (result.success) {
                    studentsData = result.students;
                    console.log("studentsData after fetch:", studentsData); // Log data after fetch
                    renderStudentsTable(); // Render with filters
                } else {
                    displayMessage(document.getElementById('studentMessage'), result.message || 'Failed to fetch students.', 'error');
                }
            } catch (error) {
                console.error("Error fetching students:", error);
                displayMessage(document.getElementById('studentMessage'), 'An error occurred while fetching students. Please check your backend.', 'error');
            }
        }
        /**
         * Renders the students table with the provided data, applying gender and class filters.
         */
        function renderStudentsTable() {
            const tableBody = document.getElementById('student-directory-body');
            tableBody.innerHTML = '';
            const selectedGender = document.getElementById('studentGenderFilter').value;
            const selectedClass = document.getElementById('studentClassFilter').value;
            const filteredStudents = studentsData.filter(student => {
                const matchesGender = (selectedGender === 'all' || (student.gender && student.gender.toLowerCase() === selectedGender.toLowerCase()));
                const matchesClass = (selectedClass === 'all' || (student.class_id && student.class_id == selectedClass));
                return matchesGender && matchesClass;
            });
            console.log(`Rendering Students Table. Total students: ${studentsData.length}, Filtered students: ${filteredStudents.length}`); // New log
            if (filteredStudents.length === 0) {
                tableBody.innerHTML = `<tr><td colspan="7" class="px-6 py-4 text-center text-gray-500">No students found matching your criteria.</td></tr>`;
                return;
            }
            filteredStudents.forEach(student => {
                const row = document.createElement('tr');
                row.className = 'hover:bg-gray-50 transition-colors duration-200';
                row.innerHTML = `
                    <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">${student.student_id}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${student.first_name} ${student.last_name}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${student.date_of_birth || 'N/A'}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${student.gender || 'N/A'}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${student.class_name || 'N/A'}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${student.parent_email || 'N/A'}</td>
                    <td class="px-6 py-4 whitespace-nowrap text-sm font-medium">
                        <button onclick="editStudent(${student.student_id})" class="text-indigo-600 hover:text-indigo-900 mr-3">Edit</button>
                        <button onclick="deleteStudent(${student.student_id})" class="text-red-600 hover:text-red-900">Delete</button>
                    </td>
                `;
                tableBody.appendChild(row);
            });
        }
        async function openAddStudentModal() {
            const modal = document.getElementById('studentModal');
            const form = document.getElementById('studentForm');
            const title = document.getElementById('studentModalTitle');
            const messageBox = document.getElementById('studentMessage');
            title.textContent = 'Add New Student';
            form.reset();
            document.getElementById('studentId').value = '';
            messageBox.classList.add('hidden');
            // Populate class dropdown
            await populateClassDropdown('studentClassSelect');
            modal.style.display = 'flex';
            console.log("Student modal opened for adding.");
        }
        async function editStudent(studentId) {
            const student = studentsData.find(s => s.student_id == studentId);
            if (!student) {
                displayMessage(document.getElementById('studentMessage'), 'Student not found for editing.', 'error');
                console.error('Student not found in studentsData for ID:', studentId);
                return;
            }
            const modal = document.getElementById('studentModal');
            const form = document.getElementById('studentForm');
            const title = document.getElementById('studentModalTitle');
            const messageBox = document.getElementById('studentMessage');
            title.textContent = 'Edit Student';
            document.getElementById('studentId').value = student.student_id;
            document.getElementById('studentFirstName').value = student.first_name;
            document.getElementById('studentLastName').value = student.last_name;
            document.getElementById('studentDOB').value = student.date_of_birth;
            document.getElementById('studentGender').value = student.gender;
            document.getElementById('studentParentEmail').value = student.parent_email;
            messageBox.classList.add('hidden');
            // Populate and pre-select class dropdown
            await populateClassDropdown('studentClassSelect');
            document.getElementById('studentClassSelect').value = student.class_id;
            modal.style.display = 'flex';
            console.log("Student modal opened for editing student ID:", studentId);
        }
        async function handleStudentFormSubmit(event) {
            event.preventDefault();
            const form = event.target;
            const formData = new FormData(form);
            const studentId = document.getElementById('studentId').value;
            const messageBox = document.getElementById('studentMessage');
            messageBox.classList.add('hidden');
            let url = '';
            if (studentId) {
                url = '/api/update-student/';
                formData.append('student_id', studentId);
            } else {
                url = '/api/add-student/';
            }
            try {
                const response = await fetch(url, {
                    method: 'POST',
                    body: formData
                });
                if (!response.ok) {
                    const errorText = await response.text();
                    console.error("Student Form Submit - HTTP error response:", errorText); // Added log
                    throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
                }
                const result = await response.json();
                console.log("Student Form Submit - Backend response:", result); // Added log
                if (result.success) {
                    displayMessage(messageBox, result.message, 'success');
                    form.reset();
                    document.getElementById('studentModal').style.display = 'none';
                    fetchStudents();
                } else {
                    displayMessage(messageBox, result.message || 'Operation failed.', 'error');
                }
            } catch (error) {
                console.error("Error submitting student form:", error);
                displayMessage(messageBox, 'An error occurred. Please try again.', 'error');
            }
        }
        async function deleteStudent(studentId) {
            const messageBox = document.getElementById('studentMessage'); // Get message box for this section
            showCustomConfirm('Are you sure you want to delete this student? This will also affect their user account (if linked) and all associated exam results.', async (confirmed) => {
                if (!confirmed) {
                    console.log("Student deletion cancelled.");
                    return;
                }
                console.log("Attempting to delete student ID:", studentId);
                try {
                    const formData = new FormData();
                    formData.append('student_id', studentId);
                    const response = await fetch('/api/delete-student/', {
                        method: 'POST',
                        body: formData
                    });
                    if (!response.ok) {
                        const errorText = await response.text();
                        console.error("Delete Student - HTTP error response:", errorText); // Added log
                        throw new Error(`HTTP error! status: ${response.status}. Response: ${errorText}`);
                    }
                    const result = await response.json();
                    console.log("Delete Student - Parsed Backend response:", result); // Added log
                    if (result.success) {
                        displayMessage(messageBox, result.message, 'success');
                        fetchStudents();
                        // Also refresh users if user accounts are linked and cascade delete is set up
                        fetchUsers();
                        // Also refresh exam results as student data might affect them
                        fetchExamResults();
                    } else {
                        console.error("Delete Student - Backend reported error:", result.message);
                        displayMessage(messageBox, result.message || 'Failed to delete student.', 'error');
                    }
                } catch (error) {
                    console.error("Error deleting student:", error);
                    displayMessage(messageBox, 'An error occurred while deleting student. Please try again.', 'error');
                }
            });
        }
        // --- Helper Functions for Dropdowns ---
        async function populateStudentDropdown(selectId) {
            const selectElement = document.getElementById(selectId);
            selectElement.innerHTML = '<option value="">Select Student</option>';
            try {
                // Ensure studentsData is populated by fetching it if not already
                if (studentsData.length === 0) {
                    await fetchStudents(); // This will populate studentsData
                }
                studentsData.forEach(student => {
                    const option = document.createElement('option');
                    option.value = student.student_id;
                    option.textContent = `${student.first_name} ${student.last_name} (${student.class_name})`;
                    selectElement.appendChild(option);
                });
            } catch (error) {
                console.error('Error populating student dropdown:', error);
            }
        }
        async function populateSubjectDropdown(selectId) {
            const selectElement = document.getElementById(selectId);
            // Changed default option value to 'all' and text to 'All Subjects'
            selectElement.innerHTML = '<option value="all">All Subjects</option>';
            // Ensure subjectsData is populated by fetching it if not already
            if (subjectsData.length === 0) {
                await fetchSubjects(); // This will populate subjectsData
            }
            subjectsData.forEach(subject => {
                const option = document.createElement('option');
                option.value = subject.subject_id;
                option.textContent = subject.subject_name;
                selectElement.appendChild(option);
            });
        }
        async function populateClassDropdown(selectId) {
            const selectElement = document.getElementById(selectId);
            // Changed default option value to 'all' and text to 'All Classes'
            selectElement.innerHTML = '<option value="all">All Classes</option>';
            // Ensure classesData is populated by fetching it if not already
            if (classesData.length === 0) {
                await fetchClasses(); // This will populate classesData
            }
            classesData.forEach(cls => {
                const option = document.createElement('option');
                option.value = cls.class_id;
                option.textContent = cls.class_name;
                selectElement.appendChild(option);
            });
        }
        async function populateClassesForUserModal(selectedClassId = null) {
            const selectElement = document.getElementById('userClassSelect');
            selectElement.innerHTML = '<option value="">Select Class</option>'; // Keep "Select Class" for user modal
            // Ensure classesData is populated by fetching it if not already
            if (classesData.length === 0) {
                await fetchClasses(); // This will populate classesData
            }
            classesData.forEach(classItem => {
                const option = document.createElement('option');
                option.value = classItem.class_id;
                option.textContent = classItem.class_name;
                selectElement.appendChild(option);
            });
            if (selectedClassId) {
                selectElement.value = selectedClassId;
            }
        }
        /**
         * Populates the subjects dropdown for the teacher role (single subject).
         * @param {number|null} selectedSubjectId - The ID of the subject to pre-select, or null.
         */
        async function populateSubjectsForTeacherModal(selectedSubjectId = null) {
            const selectElement = document.getElementById('userSubjectsSelect');
            selectElement.innerHTML = '<option value="">Select Subject</option>'; // Keep "Select Subject" for user modal
            // Ensure subjectsData is populated
            if (subjectsData.length === 0) {
                await fetchSubjects();
            }
            subjectsData.forEach(subject => {
                const option = document.createElement('option');
                option.value = subject.subject_id;
                option.textContent = subject.subject_name;
                selectElement.appendChild(option);
            });
            if (selectedSubjectId !== null) {
                selectElement.value = selectedSubjectId;
            }
        }
        /**
         * Populates the exam dropdown, filtered by subject.
         * @param {string} selectId - The ID of the select element for exams.
         * @param {number} selectedSubjectId - The ID of the currently selected subject.
         */
        function populateExamDropdown(selectId, selectedSubjectId) {
            const selectElement = document.getElementById(selectId);
            selectElement.innerHTML = '<option value="">Select Exam</option>'; // Keep "Select Exam" for exam result modal
            if (!selectedSubjectId || selectedSubjectId === 'all') return; // If 'all' is selected for subject, clear exams
            // Filter exams only by subject
            let filteredExams = examsData.filter(exam => exam.subject_id == selectedSubjectId);
            console.log(`Populating Exam Dropdown for Subject ID ${selectedSubjectId}. Filtered Exams:`, filteredExams); // Added log

            filteredExams.forEach(exam => {
                const option = document.createElement('option');
                option.value = exam.exam_id; // Use the actual exam_id as the value
                option.textContent = `${exam.exam_name} (${exam.exam_date})`;
                console.log(`Adding option: value=${exam.exam_id}, text=${option.textContent}, Type: ${typeof exam.exam_id}`); // New log for each option with type
                selectElement.appendChild(option);
            });
        }
        /**
         * Populates the exam type dropdown with predefined values.
         * This function is no longer used for filtering in the Exam Result modal.
         * It remains for the main Exam modal if needed.
         * @param {string} selectId - The ID of the select element.
         * @param {string} selectedValue - The value to pre-select (optional).
         */
        function populateExamTypeDropdown(selectId, selectedValue = null) {
            const selectElement = document.getElementById(selectId);
            selectElement.innerHTML = '<option value="all">All Exam Types</option>'; // Default to 'All Exam Types'
            examTypes.forEach(type => {
                const option = document.createElement('option');
                option.value = type;
                option.textContent = type;
                selectElement.appendChild(option);
            });
            if (selectedValue) {
                selectElement.value = selectedValue;
            }
        }
        // --- Event Listeners and Initial Setup ---
        document.addEventListener('DOMContentLoaded', async () => {
            // Pre-fetch all data on page load
            console.log("DOM Content Loaded. Initiating all data fetches...");
            await Promise.all([
                fetchUsers(),
                fetchClasses(),
                fetchSubjects(),
                fetchExams(),
                fetchExamResults(),
                fetchStudents()
            ]);
            console.log("All initial data fetches completed.");
            // Tab switching logic
            const tabs = document.querySelectorAll('#adminTabs a');
            const contentSections = document.querySelectorAll('.content-section');
            tabs.forEach(tab => {
                tab.addEventListener('click', async (e) => { // Made async to await dropdown populations
                    e.preventDefault();
                    // Remove active class from all tabs and hide all content sections
                    tabs.forEach(t => {
                        t.classList.remove('active-tab');
                        t.classList.remove('text-blue-600', 'border-blue-600'); // Remove specific active styling
                        t.classList.add('hover:text-gray-600', 'hover:border-gray-300'); // Re-add hover styles
                    });
                    contentSections.forEach(section => section.classList.add('hidden'));
                    // Add active class to clicked tab
                    e.target.classList.add('active-tab', 'text-blue-600', 'border-blue-600');
                    e.target.classList.remove('hover:text-gray-600', 'hover:border-gray-300'); // Remove hover styles from active tab
                    // Show corresponding content section
                    const targetId = e.target.id.replace('tab', 'content');
                    document.getElementById(targetId).classList.remove('hidden');
                    // Reset filters to 'all' and re-render tables based on the active tab
                    if (targetId === 'contentUsers') {
                        document.getElementById('userRoleFilter').value = 'all'; // Reset filter
                        document.getElementById('userSearchInput').value = ''; // Clear search
                        renderUsersTable();
                    } else if (targetId === 'contentClasses') {
                        document.getElementById('classSearchInput').value = ''; // Clear search
                        renderClassesTable();
                    } else if (targetId === 'contentSubjects') {
                        document.getElementById('subjectSearchInput').value = ''; // Clear search
                        renderSubjectsTable();
                    } else if (targetId === 'contentExams') {
                        await populateSubjectDropdown('examSubjectFilter'); // Ensure filter options are fresh
                        document.getElementById('examSubjectFilter').value = 'all'; // Reset filter
                        populateExamTypeDropdown('examTypeFilter'); // Ensure filter options are fresh
                        document.getElementById('examTypeFilter').value = 'all'; // Reset filter
                        renderExamsTable();
                    } else if (targetId === 'contentExamResults') {
                        await populateSubjectDropdown('examResultSubjectFilter'); // Ensure filter options are fresh
                        document.getElementById('examResultSubjectFilter').value = 'all'; // Reset filter
                        populateExamTypeDropdown('examResultExamTypeFilter'); // Ensure filter options are fresh
                        document.getElementById('examResultExamTypeFilter').value = 'all'; // Reset filter
                        renderExamResultsTable();
                    } else if (targetId === 'contentStudents') {
                        document.getElementById('studentGenderFilter').value = 'all'; // Reset filter
                        await populateClassDropdown('studentClassFilter'); // Ensure filter options are fresh
                        document.getElementById('studentClassFilter').value = 'all'; // Reset filter
                        renderStudentsTable();
                    }
                });
            });
            // --- User Management Events ---
            document.getElementById('addUserButton').addEventListener('click', openAddUserModal);
            document.getElementById('userForm').addEventListener('submit', handleUserFormSubmit);

            // Debounced search for Users
            const debouncedUserSearch = debounce(() => {
                renderUsersTable();
            }, 300);
            document.getElementById('userSearchInput').addEventListener('input', debouncedUserSearch);
            document.getElementById('userRoleFilter').addEventListener('change', renderUsersTable);
            // Event listener for userRole change to show/hide student-specific fields and teacher-specific fields
            document.getElementById('userRole').addEventListener('change', async function() {
                const selectedRole = this.value;
                const isStudent = selectedRole === 'student';
                document.getElementById('userDOBDiv').classList.toggle('hidden', !isStudent);
                document.getElementById('userGenderDiv').classList.toggle('hidden', !isStudent);
                document.getElementById('userClassDiv').classList.toggle('hidden', !isStudent);
                document.getElementById('userParentEmailDiv').classList.toggle('hidden', !isStudent);
                const isTeacher = selectedRole === 'teacher';
                document.getElementById('userSubjectsDiv').classList.toggle('hidden', !isTeacher);
                // Set required attribute based on role
                if (isStudent) {
                    document.getElementById('userDOB').setAttribute('required', 'required');
                    document.getElementById('userGender').setAttribute('required', 'required');
                    document.getElementById('userClassSelect').setAttribute('required', 'required');
                    document.getElementById('userParentEmail').setAttribute('required', 'required');
                } else {
                    document.getElementById('userDOB').removeAttribute('required');
                    document.getElementById('userGender').removeAttribute('required');
                    document.getElementById('userClassSelect').removeAttribute('required');
                    document.getElementById('userParentEmail').removeAttribute('required');
                    // Optionally clear values when hidden
                    document.getElementById('userDOB').value = '';
                    document.getElementById('userGender').value = '';
                    document.getElementById('userClassSelect').value = '';
                    document.getElementById('userParentEmail').value = '';
                }
                if (isTeacher) {
                    await populateSubjectsForTeacherModal(); // Populate subjects for teacher when selected
                } else {
                    document.getElementById('userSubjectsSelect').innerHTML = ''; // Clear subjects if not a teacher
                }
            });
            // --- Class Management Events ---
            document.getElementById('addClassButton').addEventListener('click', openAddClassModal);
            document.getElementById('classForm').addEventListener('submit', handleClassFormSubmit);

            // Debounced search for Classes (only search input, no filter button)
            const debouncedClassSearch = debounce(() => {
                renderClassesTable();
            }, 300);
            document.getElementById('classSearchInput').addEventListener('input', debouncedClassSearch);
            // --- Subject Management Events ---
            document.getElementById('addSubjectButton').addEventListener('click', openAddSubjectModal);
            document.getElementById('subjectForm').addEventListener('submit', handleSubjectFormSubmit);

            // Debounced search for Subjects (only search input, no filter button)
            const debouncedSubjectSearch = debounce(() => {
                renderSubjectsTable();
            }, 300);
            document.getElementById('subjectSearchInput').addEventListener('input', debouncedSubjectSearch);
            // --- Exam Management Events ---
            document.getElementById('addExamButton').addEventListener('click', openAddExamModal);
            document.getElementById('examForm').addEventListener('submit', handleExamFormSubmit);

            // Filters for Exams
            document.getElementById('examSubjectFilter').addEventListener('change', renderExamsTable);
            document.getElementById('examTypeFilter').addEventListener('change', renderExamsTable);
            // --- Exam Result Management Events ---
            document.getElementById('addExamResultButton').addEventListener('click', openAddExamResultModal);
            document.getElementById('examResultForm').addEventListener('submit', handleExamResultFormSubmit);

            // Filters for Exam Results
            document.getElementById('examResultSubjectFilter').addEventListener('change', renderExamResultsTable);
            document.getElementById('examResultExamTypeFilter').addEventListener('change', renderExamResultsTable);
            // Centralized listener for resultSubjectSelect
            const resultSubjectSelect = document.getElementById('resultSubjectSelect');
            if (resultSubjectSelect) {
                resultSubjectSelect.addEventListener('change', () => {
                    const selectedSubjectId = resultSubjectSelect.value;
                    populateExamDropdown('resultExamSelect', selectedSubjectId);
                });
            }
            // --- Student Management Events (New) ---
            // Removed: document.getElementById('addStudentButton').addEventListener('click', openAddStudentModal);
            document.getElementById('studentForm').addEventListener('submit', handleStudentFormSubmit);

            // Filters for Students
            document.getElementById('studentGenderFilter').addEventListener('change', renderStudentsTable);
            document.getElementById('studentClassFilter').addEventListener('change', renderStudentsTable);
            // Modal Close Buttons (for 'x' icon and clicking outside the content)
            document.querySelectorAll('.modal .close-button').forEach(button => {
                button.addEventListener('click', (e) => {
                    e.target.closest('.modal').style.display = 'none'; // Hide the closest parent modal
                });
            });
            document.querySelectorAll('.modal').forEach(modal => {
                modal.addEventListener('click', (e) => {
                    if (e.target === modal) { // If the click is directly on the modal background (not content)
                        modal.style.display = 'none'; // Hide the modal
                    }
                });
            });
        });