
let complaints = JSON.parse(localStorage.getItem("complaints")) || [];

function displayAdminComplaints(list = complaints)  {
    const container = document.getElementById("adminComplaints");

    if (complaints.length === 0) {
        container.textContent = "No complaints submitted yet.";
        return;
    }

    container.innerHTML = "";

    complaints.forEach(function(complaint) {
        const item = document.createElement("div");

        const title = document.createElement("h3");
        title.textContent = complaint.title;
const id = document.createElement("p");
id.textContent = "Complaint ID: " + complaint.id;

        const name = document.createElement("p");
        name.textContent = "Student: " + complaint.name;

        const category = document.createElement("p");
        category.textContent = "Category: " + complaint.category;

        const description = document.createElement("p");
        description.textContent = "Description: " + complaint.description;

        const status = document.createElement("p");
        status.textContent = "Status: " + complaint.status;

        const select = document.createElement("select");

        ["Pending", "In Progress", "Resolved"].forEach(function(value) {
            const option = document.createElement("option");
            option.value = value;
            option.textContent = value;
            select.appendChild(option);
        });

        select.value = complaint.status;

        select.addEventListener("change", function() {
            complaint.status = select.value;
            localStorage.setItem("complaints", JSON.stringify(complaints));
            displayAdminComplaints();
        });

const deleteButton = document.createElement("button");
deleteButton.textContent = "Delete Complaint";

deleteButton.addEventListener("click", function() {
    if (confirm("Are you sure you want to delete this complaint?")) {
        complaints = complaints.filter(function(c) {
            return c.id !== complaint.id;
        });

        localStorage.setItem("complaints", JSON.stringify(complaints));
        displayAdminComplaints();
    }
});


        item.append(title, id, name, category, description, status, select, deleteButton);
        container.appendChild(item);
    });
}

displayAdminComplaints();

function logout() {
    window.location.href = "login.html";
}
document.getElementById("searchComplaint").addEventListener("input", function() {
    const searchValue = this.value.toLowerCase();

    const filteredComplaints = complaints.filter(function(complaint) {
        return (
            String(complaint.id).includes(searchValue) ||
            complaint.name.toLowerCase().includes(searchValue) ||
            complaint.category.toLowerCase().includes(searchValue) ||
            complaint.status.toLowerCase().includes(searchValue)
        );
    });

    displayAdminComplaints(filteredComplaints);
});