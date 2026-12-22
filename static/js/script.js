
const taskForm = document.getElementById("taskForm");
const taskList = document.getElementById("taskList");
const message = document.getElementById("formMessage");

// Load Tasks
async function loadTasks() {
    try {
        const response = await fetch("/api/tasks");

        if (!response.ok) {
            throw new Error("Unable to load tasks");
        }

        const tasks = await response.json();

        taskList.innerHTML = "";

        let completed = 0;

        if (tasks.length === 0) {
            taskList.innerHTML =
                "<p>No tasks yet. Add your first task!</p>";
        }

        tasks.forEach(task => {

            if (task.completed) completed++;

            const card = document.createElement("div");
            card.className = "dynamic-task";

            if (task.completed) {
                card.classList.add("done-task");
            }

            const details = document.createElement("div");

            const title = document.createElement("h3");
            title.textContent = task.title;

            const description = document.createElement("p");
            description.textContent =
                task.description || "No description";

            const priority = document.createElement("p");
            priority.textContent = "Priority: " + task.priority;

            const dueDate = document.createElement("p");
            dueDate.textContent = task.due_date
                ? "Due: " + task.due_date.replace("T", " ")
                : "No due date";

            details.append(title, description, priority, dueDate);

            const actions = document.createElement("div");
            actions.className = "task-actions";

            const completeButton = document.createElement("button");
            completeButton.className = "complete-btn";
            completeButton.textContent = task.completed
                ? "Undo"
                : "Complete";

            completeButton.addEventListener("click", () => {
                updateTask(task.id, !Boolean(task.completed));
            });

            const deleteButton = document.createElement("button");
            deleteButton.className = "delete-btn";
            deleteButton.textContent = "Delete";

            deleteButton.addEventListener("click", () => {
                deleteTask(task.id);
            });

            actions.append(completeButton, deleteButton);
            card.append(details, actions);
            taskList.appendChild(card);
        });

        const pending = tasks.length - completed;

        document.getElementById("totalTasks").textContent =
            tasks.length;

        document.getElementById("completedTasks").textContent =
            completed;

        document.getElementById("pendingTasks").textContent =
            pending;

        const progress = tasks.length
            ? Math.round((completed / tasks.length) * 100)
            : 0;

        document.getElementById("productivity").textContent =
            progress + "%";

        // Refresh Smart Schedule
        await loadConflicts();
        await loadSuggestions();

        // Refresh daily schedule if a date is selected
        const selectedDate =
            document.getElementById("scheduleDate").value;

        if (selectedDate) {
            await loadDailySchedule();
        }

    } catch (error) {
        taskList.textContent =
            "Error loading tasks. Please refresh.";

        console.error(error);
    }
}


// Add Task
taskForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    const task = {
        title: document.getElementById("taskTitle").value.trim(),
        description: document.getElementById("taskDescription").value,
        due_date: document.getElementById("taskDate").value.split("T")[0],
        priority: document.getElementById("taskPriority").value,
        start_time: document.getElementById("taskTime").value,
        duration: document.getElementById("taskDuration").value,
        location: document.getElementById("taskLocation").value.trim()
    };

    try {
        const response = await fetch("/api/tasks", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(task)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Unable to add task");
        }

        message.textContent = "Task added successfully!";

        taskForm.reset();

        await loadTasks();

    } catch (error) {
        message.textContent = error.message;
        console.error(error);
    }
});


// Update Task
async function updateTask(id, completed) {

    try {
        const response = await fetch("/api/tasks/" + id, {
            method: "PATCH",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ completed })
        });

        if (!response.ok) {
            throw new Error("Unable to update task");
        }

        await loadTasks();

    } catch (error) {
        alert(error.message);
    }
}




// Delete Task
async function deleteTask(id) {

    if (!confirm("Are you sure you want to delete this task?")) {
        return;
    }

    try {
        const response = await fetch("/api/tasks/" + id, {
            method: "DELETE"
        });

        if (!response.ok) {
            throw new Error("Unable to delete task");
        }

        await loadTasks();

    } catch (error) {
        alert(error.message);
    }
}


// Schedule Conflict Detection
async function loadConflicts() {

    const conflictList =
        document.getElementById("conflictList");

    try {
        const response =
            await fetch("/api/schedule/analyze");

        if (!response.ok) {
            throw new Error("Unable to check schedule");
        }

        const data = await response.json();

        conflictList.innerHTML = "";

        if (data.total_conflicts === 0) {
            conflictList.textContent =
                "No schedule conflicts found!";
            return;
        }

        data.conflicts.forEach(conflict => {

            const alertBox = document.createElement("div");
            alertBox.className = "conflict-warning";

            const heading = document.createElement("h4");
            heading.textContent = "⚠️ Schedule Conflict!";

            const details = document.createElement("p");
            details.textContent =
                conflict.task1 + " overlaps with " +
                conflict.task2;

            const date = document.createElement("p");
            date.textContent = "Date: " + conflict.date;

            alertBox.append(heading, details, date);
            conflictList.appendChild(alertBox);
        });

    } catch (error) {
        conflictList.textContent =
            "Unable to check schedule.";

        console.error(error);
    }
}


// Smart Time Suggestions

async function loadSuggestions() {

    const suggestionList =
        document.getElementById("suggestionList");

    try {
        const response =
            await fetch("/api/schedule/suggestions");

        if (!response.ok) {
            throw new Error("Unable to load suggestions");
        }

        const data = await response.json();

        suggestionList.innerHTML = "";

        if (!data.suggestions ||
            data.suggestions.length === 0) {

            suggestionList.textContent =
                "No time suggestions available!";

            return;
        }

        data.suggestions.forEach(suggestion => {

            const box = document.createElement("div");
            box.className = "suggestion-card";

            const heading = document.createElement("h4");
            heading.textContent = "💡 " + suggestion.task_title;

            const current = document.createElement("p");
            current.textContent =
                "Current Time: " + suggestion.current_time;

            const suggested = document.createElement("p");
            suggested.textContent =
                "Suggested Time: " + suggestion.suggested_time;

            const info = document.createElement("p");
            info.textContent = suggestion.message;

            box.append(heading, current, suggested, info);

            if (suggestion.suggested_time !== "No free slot") {

                const applyButton =
                    document.createElement("button");

                applyButton.textContent = "Apply Suggestion";
                applyButton.className = "apply-suggestion-btn";

                applyButton.addEventListener("click", async () => {

                    applyButton.disabled = true;
                    applyButton.textContent = "Applying...";

                    try {
                        const updateResponse = await fetch(
                            `/api/tasks/${suggestion.task_id}`,
                            {
                                method: "PATCH",
                                headers: {
                                    "Content-Type": "application/json"
                                },
                                body: JSON.stringify({
                                    start_time: suggestion.suggested_time
                                })
                            }
                        );

                        const result = await updateResponse.json();

                        if (!updateResponse.ok) {
                            throw new Error(result.error || "Update failed");
                        }

                        alert("Suggestion applied successfully!");

                        await loadTasks();

                    } catch (error) {

                        alert("Unable to apply suggestion: " + error.message);

                        applyButton.disabled = false;
                        applyButton.textContent = "Apply Suggestion";
                    }
                });

                box.appendChild(applyButton);
            }

            suggestionList.appendChild(box);
        });

    } catch (error) {

        suggestionList.textContent =
            "Unable to load suggestions.";

        console.error(error);
    }
}


// Step 22 - Smart Daily Schedule
async function loadDailySchedule() {

    const selectedDate =
        document.getElementById("scheduleDate").value;

    const scheduleList =
        document.getElementById("dailyScheduleList");

    if (!selectedDate) {
        scheduleList.textContent =
            "Please select a date.";
        return;
    }

    try {
        const response = await fetch("/api/tasks");

        if (!response.ok) {
            throw new Error("Unable to load tasks");
        }

        const tasks = await response.json();

        const dailyTasks = tasks
            .filter(task =>
                task.due_date &&
                task.due_date.split("T")[0] === selectedDate
            )
            .sort((a, b) =>
                (a.start_time || "99:99").localeCompare(
                    b.start_time || "99:99"
                )
            );

        if (dailyTasks.length === 0) {
            scheduleList.innerHTML =
                "<p>No tasks found for this date.</p>";
            return;
        }

        scheduleList.innerHTML = "";

        dailyTasks.forEach(task => {

            const card = document.createElement("div");
            card.className = "daily-task-card";

            const heading = document.createElement("h3");
            heading.textContent = task.title;

            const time = document.createElement("p");
            time.textContent =
                "⏰ Time: " + (task.start_time || "Not set");

            const duration = document.createElement("p");
            duration.textContent =
                "⏳ Duration: " + (task.duration || 60) +
                " minutes";

            const priority = document.createElement("p");
            priority.textContent =
                "⭐ Priority: " + task.priority;

            const status = document.createElement("p");
            status.textContent =
                "Status: " +
                (task.completed ? "Completed" : "Pending");

            card.append(
                heading,
                time,
                duration,
                priority,
                status
            );

            scheduleList.appendChild(card);
        });

    } catch (error) {
        scheduleList.textContent =
            "Unable to load schedule.";

        console.error(error);
    }
}


// Date Selection Event
document.getElementById("scheduleDate")
    .addEventListener("change", loadDailySchedule);


// Initial Load
loadTasks();
// Logout Function
document.getElementById("logoutBtn").addEventListener("click", async function() {

    const response = await fetch("/api/logout", {
        method: "POST"
    });

    if (response.ok) {
        window.location.href = "/login";
    } else {
        alert("Logout failed!");
    }

});