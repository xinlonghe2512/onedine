document.addEventListener("DOMContentLoaded", function() {
    const passwordInput = document.getElementById('password');
    const strengthBars = document.querySelectorAll('.strength-bar');

    passwordInput.addEventListener('input', function() {
        const strength = evaluatePasswordStrength(passwordInput.value);
        updateStrengthMeter(strength);
    });

    function evaluatePasswordStrength(password) {
        let strength = 0;
        if (password.length >= 8) strength++;
        if (/[A-Z]/.test(password)) strength++;
        if (/[0-9]/.test(password)) strength++;
        if (/[^A-Za-z0-9]/.test(password)) strength++;
        return strength;
    }

    function updateStrengthMeter(strength) {
        strengthBars.forEach((bar, index) => {
            if (index < strength) {
                if (strength === 1) {
                    bar.classList.add('weak');
                    bar.classList.remove('fair', 'good', 'strong');
                } else if (strength === 2) {
                    bar.classList.add('fair');
                    bar.classList.remove('weak', 'good', 'strong');
                } else if (strength === 3) {
                    bar.classList.add('good');
                    bar.classList.remove('weak', 'fair', 'strong');
                } else if (strength === 4) {
                    bar.classList.add('strong');
                    bar.classList.remove('weak', 'fair', 'good');
                }
            } else {
                bar.classList.remove('weak', 'fair', 'good', 'strong');
            }
        });
    }
});
