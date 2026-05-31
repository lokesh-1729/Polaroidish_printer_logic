// =====================================================
// GET DOM ELEMENTS
// =====================================================

const codeForm = document.getElementById('codeForm');
const codeInput = document.getElementById('codeInput');
const codeEntryScreen = document.getElementById('codeEntryScreen');
const printingScreen = document.getElementById('printingScreen');


// =====================================================
// CONFIG
// =====================================================

const API_BASE_URL = 'http://100.90.233.47:8000';

// Adjust this according to REAL print speed
const SECONDS_PER_IMAGE = 2;


// =====================================================
// STORE VARIABLES
// =====================================================

let currentImages = [];
let saveLocation = '';


// =====================================================
// HANDLE FORM SUBMISSION
// =====================================================

codeForm.addEventListener('submit', async function(event) {

    event.preventDefault();

    const code = codeInput.value.trim();

    // =================================================
    // VALIDATE CODE
    // =================================================

    if (code.length < 4) {

        codeInput.classList.add('error');

        setTimeout(() => {
            codeInput.classList.remove('error');
        }, 500);

        return;
    }

    // =================================================
    // DISABLE FORM
    // =================================================

    codeInput.disabled = true;

    const submitBtn =
        codeForm.querySelector('button[type="submit"]');

    submitBtn.disabled = true;
    submitBtn.textContent = 'Loading...';

    try {

        // =================================================
        // STEP 1:
        // GET IMAGE COUNT FAST
        // =================================================

        console.log('Fetching order info...');

        const infoResponse = await fetch(
            `${API_BASE_URL}/api/order-info/${code}`
        );

        if (!infoResponse.ok) {

            if (infoResponse.status === 404) {

                throw new Error(
                    'Order not found. Please check your code.'
                );
            }

            throw new Error(
                'Failed to fetch order information.'
            );
        }

        const infoData = await infoResponse.json();

        console.log('Order Info:', infoData);

        if (
            !infoData.success ||
            !infoData.image_count ||
            infoData.image_count <= 0
        ) {
            throw new Error(
                'No images found for this order.'
            );
        }

        // =================================================
        // STEP 2:
        // CALCULATE DURATION
        // =================================================

        const imageCount = infoData.image_count;

        const printingDuration =
            imageCount *
            SECONDS_PER_IMAGE *
            1000;

        console.log(
            `Printing Duration: ${
                printingDuration / 1000
            } seconds`
        );

        // =================================================
        // STEP 3:
        // SHOW ANIMATION IMMEDIATELY
        // =================================================

        showPrintingScreen(
            code,
            imageCount,
            printingDuration,
            ''
        );

        // =================================================
        // STEP 4:
        // START PRINTING IN BACKGROUND
        // DO NOT USE AWAIT HERE
        // =================================================

        fetch(`${API_BASE_URL}/process`, {

            method: 'POST',

            headers: {
                'Content-Type': 'application/json'
            },

            body: JSON.stringify({
                order_code: code
            })

        })
        .then(async (response) => {

            const data = await response.json();

            console.log('Print Response:', data);

            if (data.status !== 'success') {

                console.error(
                    'Printing failed:',
                    data.message
                );
            }

        })
        .catch((error) => {

            console.error(
                'Background printing failed:',
                error
            );
        });

    } catch (error) {

        console.error(error);

        alert(error.message);

        returnToCodeEntry();
    }
});


// =====================================================
// INPUT CLEANUP
// =====================================================

codeInput.addEventListener('input', function() {

    codeInput.classList.remove('error');

    this.value = this.value
        .toUpperCase()
        .replace(/[^A-Z0-9-]/g, '');
});


// =====================================================
// SHOW PRINTING SCREEN
// =====================================================

function showPrintingScreen(
    code,
    imageCount,
    duration,
    location
) {

    saveLocation = location;

    console.log(`=== STARTING PRINT ANIMATION ===`);
    console.log(`Code: ${code}`);
    console.log(`Image Count: ${imageCount}`);
    console.log(`Duration: ${duration}ms`);

    // =================================================
    // HIDE INPUT SCREEN
    // =================================================

    codeEntryScreen.classList.add('hidden');

    // =================================================
    // UPDATE TITLE
    // =================================================

    const printingTitle =
        printingScreen.querySelector('.printing-title');

    printingTitle.textContent =
        `Printing ${imageCount} image${
            imageCount > 1 ? 's' : ''
        }...`;

    // =================================================
    // SHOW PRINT SCREEN
    // =================================================

    printingScreen.classList.remove('hidden');

    console.log('Printing screen visible');

    // =================================================
    // START PROGRESS BAR
    // =================================================

    const progressFill =
        document.querySelector('.progress-fill');

    // Reset animation
    progressFill.style.animation = 'none';

    // Force reflow
    progressFill.offsetHeight;

    requestAnimationFrame(() => {

        progressFill.style.animation =
            `fillProgress ${
                duration / 1000
            }s linear forwards`;

        console.log(
            `✓ Progress animation started`
        );
    });

    // =================================================
    // COMPLETE AFTER DURATION
    // =================================================

    setTimeout(() => {

        console.log(
            `=== PRINT ANIMATION COMPLETE ===`
        );

        showSuccessMessage();

        returnToCodeEntry();

    }, duration);
}


// =====================================================
// SUCCESS MESSAGE
// =====================================================

function showSuccessMessage() {

    console.log('Images printed successfully!');

    if (saveLocation) {

        console.log(
            `Images saved to: ${saveLocation}`
        );
    }

    currentImages = [];

    saveLocation = '';
}


// =====================================================
// RETURN TO INPUT SCREEN
// =====================================================

function returnToCodeEntry() {

    printingScreen.classList.add('hidden');

    codeEntryScreen.classList.remove('hidden');

    resetForm();
}


// =====================================================
// RESET FORM
// =====================================================

function resetForm() {

    codeInput.value = '';

    codeInput.disabled = false;

    const submitBtn =
        codeForm.querySelector('button[type="submit"]');

    submitBtn.disabled = false;

    submitBtn.textContent = 'Start Printing →';

    codeInput.focus();
}


// =====================================================
// PAGE LOAD
// =====================================================

window.addEventListener('load', function() {

    codeInput.focus();
});


// =====================================================
// ESCAPE KEY
// =====================================================

document.addEventListener('keydown', function(event) {

    if (
        event.key === 'Escape' &&
        !printingScreen.classList.contains('hidden')
    ) {

        returnToCodeEntry();
    }
});