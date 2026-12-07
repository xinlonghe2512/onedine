document.addEventListener('DOMContentLoaded', function() {
    var fileInput = document.getElementById('id_foodItemImage');
    var previewImg = document.getElementById('previewImg');
    var allowedTypes = ['image/jpeg', 'image/png', 'image/gif'];

    fileInput.addEventListener('change', function(event) {
        var input = event.target;
        var reader = new FileReader();
        var file = input.files[0];

        if (file && allowedTypes.indexOf(file.type) !== -1) {
            reader.onload = function() {
                previewImg.src = reader.result;
                previewImg.style.display = 'block';
            };
            reader.readAsDataURL(file);
        } else {
            previewImg.src = '';
            previewImg.style.display = 'none';
        }
    });
});

document.addEventListener('DOMContentLoaded', function() {
    var fileInput = document.getElementById('id_foodItemImage');  // Replace with your actual file input ID
    var maxSizeMB = 5;  // Example: 5 MB max file size

    fileInput.addEventListener('change', function(event) {
        var file = fileInput.files[0];
        if (file && file.size > maxSizeMB * 1024 * 1024) {
            alert('File size exceeds ' + maxSizeMB + ' MB. Please choose a smaller file.');
            fileInput.value = '';  // Clear the file input
        }
    });
});


document.addEventListener('DOMContentLoaded', function() {
    var fileInput = document.getElementById('id_foodItemImage');  // Replace with your actual file input ID
    var allowedTypes = ['image/jpeg', 'image/png', 'image/gif'];  // List of allowed MIME types

    fileInput.addEventListener('change', function(event) {
        var file = fileInput.files[0];
        if (file && allowedTypes.indexOf(file.type) === -1) {
            alert('Please choose a valid image file (JPEG, PNG, GIF).');
            fileInput.value = '';  // Clear the file input
        }
    });
});
