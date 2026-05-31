const codeForm = document.getElementById('codeForm');

const codeInput = document.getElementById('codeInput');

const codeEntryScreen =
    document.getElementById('codeEntryScreen');

const printingScreen =
    document.getElementById('printingScreen');

const API_BASE_URL = 'http://127.0.0.1:8000';

const SECONDS_PER_IMAGE = 8;


// =====================================================
// SUBMIT
// =====================================================

codeForm.addEventListener('submit', async (e) => {

    e.preventDefault();

    const code = codeInput.value.trim();

    if (code.length < 4) {
        return;
    }

    codeInput.disabled = true;

    const btn =
        codeForm.querySelector('button');

    btn.disabled = true;

    btn.textContent = 'Loading...';

    try {

        // =============================================
        // GET INFO
        // =============================================

        const response = await fetch(
            `${API_BASE_URL}/api/order-info/${code}`
        );

        const data = await response.json();

        if (!data.success) {
            throw new Error('Order not found');
        }

        const imageCount = data.image_count;

        const duration =
            imageCount *
            SECONDS_PER_IMAGE *
            1000;

        // =============================================
        // SHOW UI IMMEDIATELY
        // =============================================

        showPrintingScreen(
            imageCount,
            duration
        );

        // =============================================
        // START BACKGROUND PRINT
        // =============================================

        fetch(`${API_BASE_URL}/process`, {

            method: 'POST',

            headers: {
                'Content-Type': 'application/json'
            },

            body: JSON.stringify({
                order_code: code
            })

        });

    } catch (err) {

        alert(err.message);

        resetForm();
    }
});


// =====================================================
// PRINT SCREEN
// =====================================================

function showPrintingScreen(
    imageCount,
    duration
) {

    codeEntryScreen.classList.add('hidden');

    printingScreen.classList.remove('hidden');

    const title =
        document.querySelector('.printing-title');

    title.textContent =
        `Printing ${imageCount} image${
            imageCount > 1 ? 's' : ''
        }...`;

    const progressFill =
        document.querySelector('.progress-fill');

    progressFill.style.animation = 'none';

    progressFill.offsetHeight;

    requestAnimationFrame(() => {

        progressFill.style.animation =
            `fillProgress ${
                duration / 1000
            }s linear forwards`;

    });

    setTimeout(() => {

        returnToEntry();

    }, duration);
}


// =====================================================
// RETURN
// =====================================================

function returnToEntry() {

    printingScreen.classList.add('hidden');

    codeEntryScreen.classList.remove('hidden');

    resetForm();
}


// =====================================================
// RESET
// =====================================================

function resetForm() {

    codeInput.value = '';

    codeInput.disabled = false;

    const btn =
        codeForm.querySelector('button');

    btn.disabled = false;

    btn.textContent = 'Start Printing →';

    codeInput.focus();
}