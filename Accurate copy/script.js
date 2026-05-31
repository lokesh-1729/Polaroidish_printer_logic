// Get DOM elements
const codeForm = document.getElementById('codeForm');
const codeInput = document.getElementById('codeInput');
const codeEntryScreen = document.getElementById('codeEntryScreen');
const printingScreen = document.getElementById('printingScreen');

// Configuration
const API_BASE_URL = 'http://100.90.233.47:8000';
const SECONDS_PER_IMAGE = 10; // 2 seconds per image
ta
// Store fetched images
let currentImages = [];

// Handle form submission
codeForm.addEventListener('submit', async function(event) {
    event.preventDefault();
   
    const code = codeInput.value.trim();
   
    // Validate code (at least 4 characters)
    if (code.length < 4) {
        codeInput.classList.add('error');
        setTimeout(() => {
            codeInput.classList.remove('error');
        }, 500);
        return;
    }
   
    // Disable form while processing
    codeInput.disabled = true;
    const submitBtn = codeForm.querySelector('button[type="submit"]');
    submitBtn.disabled = true;
    submitBtn.textContent = 'Loading...';
   
    try {
        // Fetch images from API
        const response = await fetch(`${API_BASE_URL}/api/orders/${code}`);
       
        if (!response.ok) {
            if (response.status === 404) {
                throw new Error('Order not found. Please check your code.');
            }
            throw new Error('Failed to fetch images. Please try again.');
        }
       
        const data = await response.json();
       
        console.log('API Response:', data);
        console.log('Images received:', data.images);
        console.log('Save location:', data.save_location);
       
        if (!data.success || !data.images || data.images.length === 0) {
            throw new Error('No images found for this order.');
        }
       
        // Store images metadata
        currentImages = data.images;
       
        // Calculate printing duration based on image count
        const printingDuration = data.image_count * SECONDS_PER_IMAGE * 1000; // Convert to milliseconds
       
        // Show printing screen with dynamic duration
        showPrintingScreen(code, data.image_count, printingDuration, data.save_location);
       
    } catch (error) {
        // Show error and reset form
        alert(error.message);
        resetForm();
    }
});

// Remove error class on input
codeInput.addEventListener('input', function() {
    // Remove error class
    codeInput.classList.remove('error');
   
    // Convert to uppercase and allow alphanumeric and hyphens only
    this.value = this.value.toUpperCase().replace(/[^A-Z0-9-]/g, '');
});

// Store save location
let saveLocation = '';

// Save images to server function
async function saveImagesToServer(code) {
    try {
        console.log(`Saving images to server for code: ${code}`);
       
        const response = await fetch(`${API_BASE_URL}/api/save-images/${code}`, {
            method: 'POST'
        });
       
        if (!response.ok) {
            throw new Error('Failed to save images to server');
        }
       
        const result = await response.json();
        console.log('Images saved successfully:', result);
        console.log(`Location: ${result.location}`);
       
        return result;
    } catch (error) {
        console.error('Error saving images to server:', error);
        throw error;
    }
}

// Show printing screen function
function showPrintingScreen(code, imageCount, duration, location) {
    // Store the save location
    saveLocation = location;
   
    console.log(`=== STARTING PRINT ANIMATION ===`);
    console.log(`Code: ${code}`);
    console.log(`Image Count: ${imageCount}`);
    console.log(`Duration: ${duration}ms (${duration / 1000} seconds)`);
    console.log(`Saved to: ${location}`);
   
    // Hide code entry screen
    codeEntryScreen.classList.add('hidden');
   
    // Update printing message with image count
    const printingTitle = printingScreen.querySelector('.printing-title');
    printingTitle.textContent = `Printing ${imageCount} image${imageCount > 1 ? 's' : ''}...`;
   
    // Show printing screen
    printingScreen.classList.remove('hidden');
   
    console.log('Printing screen is now visible');
   
    // Reset and restart progress bar animation with dynamic duration
    //get progress fill element
    const progressFill = document.querySelector('.progress-fill');
    
    requestAnimationFrame(() => {
        setTimeout(() => {
            // Reset any existing animation
            progressFill.style.animation = 'none';
            progressFill.offsetHeight; // Force reflow
           
            // Start the animation with calculated duration
            progressFill.style.animation = `fillProgress ${duration / 1000}s ease-in-out forwards`;
           
            console.log(`✓ Progress bar animation started: ${duration / 1000} seconds`);
            console.log(`Animation will complete at: ${new Date(Date.now() + duration).toLocaleTimeString()}`);
        }, 50); // Small delay to ensure rendering is complete
    });
    // After printing duration, show success message and return to code entry
    setTimeout(() => {
        console.log(`=== PRINT ANIMATION COMPLETE ===`);
        showSuccessMessage();
        returnToCodeEntry();
    }, duration);
}

// Show success message
function showSuccessMessage() {
    console.log('Images printed successfully!');
    if (saveLocation) {
        console.log(`Images saved to: ${saveLocation}`);
    }
   
    // Clear current images and location
    currentImages = [];
    saveLocation = '';
}

// Return to code entry screen
function returnToCodeEntry() {
    // Hide printing screen
    printingScreen.classList.add('hidden');
   
    // Show code entry screen
    codeEntryScreen.classList.remove('hidden');
   
    // Reset the form
    resetForm();
}

// Reset form function
function resetForm() {
    codeInput.value = '';
    codeInput.disabled = false;
    const submitBtn = codeForm.querySelector('button[type="submit"]');
    submitBtn.disabled = false;
    submitBtn.textContent = 'Start Printing →';
    codeInput.focus();
}

// Focus on input when page loads
window.addEventListener('load', function() {
    codeInput.focus();
});

// Optional: Add keyboard shortcut (Escape to return to code entry)
document.addEventListener('keydown', function(event) {
    if (event.key === 'Escape' && !printingScreen.classList.contains('hidden')) {
        returnToCodeEntry();
    }
});

