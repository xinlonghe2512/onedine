$(document).ready(function () {
    let verificationForm; // Variable to hold the verification form to be submitted

    $('#verificationModal').on('show.bs.modal', function (event) {
        const button = $(event.relatedTarget); // Button that triggered the modal
        const actionType = button.data('action-type'); // Extract action type from data attribute
        const userEmail = button.data('email'); // Extract user email from data attribute

        $('#action_type').val(actionType); // Set the action type in the hidden field
        $('#user_email').val(userEmail); // Set the user email in the hidden field


        verificationForm = button.closest('form'); // Store the form element to be submitted later
    });

    $('#confirm-verification').on('click', function () {
        if (verificationForm) {
            verificationForm.submit(); // Submit the stored form when the "Confirm" button is clicked
        }
    });
});