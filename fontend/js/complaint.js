
document.addEventListener("DOMContentLoaded", function () {

    const complaintForm = document.getElementById("complaintForm");

    complaintForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const title = document.getElementById("title").value.trim();
        const category = document.getElementById("category").value;
        const priority = document.getElementById("priority").value;
        const location = document.getElementById("location").value.trim();
        const description = document.getElementById("description").value.trim();
        const attachment = document.getElementById("attachment").files[0];

        if (!title || !category || !priority || !location || !description) {
            alert("Please fill in all required fields.");
            return;
        }

        if (attachment) {

            if (!attachment.type.startsWith("image/")) {
                alert("Please upload a valid image file.");
                return;
            }

            if (attachment.size > 5 * 1024 * 1024) {
                alert("Image must be smaller than 5 MB.");
                return;
            }
        }

        const user_id = localStorage.getItem("user_id");

        if (!user_id) {
            alert("Please login again before submitting a complaint.");
            window.location.href = "login.html";
            return;
        }

        const formData = new FormData();

        formData.append("user_id", user_id);
        formData.append("title", title);
        formData.append("category", category);
        formData.append("priority", priority);
        formData.append("location", location);
        formData.append("description", description);

        if (attachment) {
            formData.append("attachment", attachment);
        }

        const submitButton = complaintForm.querySelector(
            'button[type="submit"]'
        );

        submitButton.disabled = true;
        submitButton.textContent = "Submitting...";

        try {

            const response = await fetch(
                "http://127.0.0.1:5000/complaints",
                {
                    method: "POST",
                    body: formData
                }
            );

            const data = await response.json();

            if (response.ok) {

                alert(data.message || "Complaint submitted successfully!");

                complaintForm.reset();

                window.location.href = "my-complaints.html";

            } else {

                alert(data.message || "Unable to submit complaint.");

            }

        } catch (error) {

            alert(
                "Cannot connect to the backend. Please check whether Flask is running."
            );

            console.error(error);

        } finally {

            submitButton.disabled = false;
            submitButton.textContent = "Submit Complaint →";

        }

    });

});
