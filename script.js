document.addEventListener('DOMContentLoaded', () => {
    const imageReplacementTools = document.querySelectorAll('.image-replacement-tool');

    imageReplacementTools.forEach(tool => {
        const fileInput = tool.querySelector('.image-input');
        const replaceImageText = tool.querySelector('.replace-image-text');

        tool.addEventListener('click', () => {
            fileInput.click();
        });

        fileInput.addEventListener('change', (event) => {
            const file = event.target.files[0];

            if (file) {
                const reader = new FileReader();

                reader.onload = (e) => {
                    let img = tool.querySelector('img');
                    if (!img) {
                        img = document.createElement('img');
                        tool.prepend(img);
                    }
                    img.src = e.target.result;
                    img.alt = 'Uploaded Image';
                    tool.classList.add('has-image');
                    if (replaceImageText) {
                        replaceImageText.style.display = 'none';
                    }
                    if (tool.id) {
                        localStorage.setItem(tool.id, e.target.result); // Save image data to local storage
                    }
                };
                reader.readAsDataURL(file);
            }
        });

        // Load saved image on page load
        if (tool.id) {
            const savedImageData = localStorage.getItem(tool.id);
            if (savedImageData) {
                let img = tool.querySelector('img');
                if (!img) {
                    img = document.createElement('img');
                    tool.prepend(img);
                }
                img.src = savedImageData;
                img.alt = 'Saved Image';
                tool.classList.add('has-image');
                if (replaceImageText) {
                    replaceImageText.style.display = 'none';
                }
            }
        }

        // Hide initial text if an image is already present (e.g., from a previous session or default)
        if (tool.querySelector('img')) {
            tool.classList.add('has-image');
            if (replaceImageText) {
                replaceImageText.style.display = 'none';
            }
        }
    });

    // Text Persistence
    document.querySelectorAll('.editable-text[id]').forEach(element => {
        const savedText = localStorage.getItem(element.id);
        if (savedText) {
            element.innerHTML = savedText;
        }

        element.addEventListener('input', () => {
            localStorage.setItem(element.id, element.innerHTML);
        });
    });

    // Color Picker functionality
    const bgColorPicker = document.getElementById('bg-color-picker');

    if (bgColorPicker) {
        bgColorPicker.addEventListener('input', (event) => {
            const selectedColor = event.target.value;
            const currentBgStyle = localStorage.getItem('globalPageBackgroundStyle') || 'solid';

            if (currentBgStyle === 'solid') {
                document.documentElement.style.setProperty('--page-background-color', selectedColor);
                localStorage.setItem('globalPageBackgroundColor', selectedColor);
            } else {
                document.documentElement.style.setProperty('--gradient-start-color', selectedColor);
                localStorage.setItem('globalGradientStartColor', selectedColor);
            }
        });

        // Apply saved color on load
        const savedColor = localStorage.getItem('globalPageBackgroundColor');
        if (savedColor) {
            document.documentElement.style.setProperty('--page-background-color', savedColor);
            bgColorPicker.value = savedColor; // Update picker to show saved color
        }

        const savedGradientStartColor = localStorage.getItem('globalGradientStartColor');
        if (savedGradientStartColor) {
            document.documentElement.style.setProperty('--gradient-start-color', savedGradientStartColor);
        }
    }

    // Gradient Style Selector functionality
    const gradientStyleSelector = document.getElementById('gradient-style-selector');

    const applyBackgroundStyle = (style) => {
        document.body.classList.remove('gradient-blue-purple', 'gradient-green-teal');
        document.documentElement.style.removeProperty('--page-background-color'); // Clear solid color if gradient

        if (style === 'solid') {
            const savedColor = localStorage.getItem('globalPageBackgroundColor') || '#f0f0f0';
            document.documentElement.style.setProperty('--page-background-color', savedColor);
            bgColorPicker.value = savedColor;
        } else {
            document.body.classList.add(style);
            const savedGradientStartColor = localStorage.getItem('globalGradientStartColor') || bgColorPicker.value;
            document.documentElement.style.setProperty('--gradient-start-color', savedGradientStartColor);
            // Ensure bgColorPicker reflects the start color of the gradient when a gradient is selected
            // If no start color is saved, default to the existing bgColorPicker.value (which might be the solid color default)
            bgColorPicker.value = savedGradientStartColor;
        }
        localStorage.setItem('globalPageBackgroundStyle', style);
    };

    if (gradientStyleSelector) {
        gradientStyleSelector.addEventListener('change', (event) => {
            applyBackgroundStyle(event.target.value);
        });

        // Apply saved background style on load, or default to blue-purple gradient
        let savedBgStyle = localStorage.getItem('globalPageBackgroundStyle');
        if (!savedBgStyle) {
            savedBgStyle = 'gradient-blue-purple'; // Set default to blue-purple gradient
            localStorage.setItem('globalPageBackgroundStyle', savedBgStyle);
        }
        gradientStyleSelector.value = savedBgStyle;
        applyBackgroundStyle(savedBgStyle);
    }

    // Font Style Selector functionality
    const fontStyleSelector = document.getElementById('font-style-selector');

    const applyFontStyles = (style) => {
        let headingFont = 'var(--font-family-default-heading)';
        let bodyFont = 'var(--font-family-default-body)';

        switch (style) {
            case 'serif':
                headingFont = 'var(--font-family-serif)';
                bodyFont = 'var(--font-family-serif)';
                break;
            case 'monospace':
                headingFont = 'var(--font-family-monospace)';
                bodyFont = 'var(--font-family-monospace)';
                break;
            case 'default':
            default:
                // Already set to default
                break;
        }
        document.documentElement.style.setProperty('--global-font-family-heading', headingFont);
        document.documentElement.style.setProperty('--global-font-family-body', bodyFont);
        localStorage.setItem('globalFontStyle', style);
    };

    if (fontStyleSelector) {
        fontStyleSelector.addEventListener('change', (event) => {
            applyFontStyles(event.target.value);
        });

        // Apply saved font style on load
        const savedFontStyle = localStorage.getItem('globalFontStyle');
        if (savedFontStyle) {
            fontStyleSelector.value = savedFontStyle;
            applyFontStyles(savedFontStyle);
        }
    }

    // Header Color Picker functionality
    const headerBgColorPicker = document.getElementById('header-bg-color-picker');
    const headerElement = document.querySelector('header');

    if (headerBgColorPicker && headerElement) {
        headerBgColorPicker.addEventListener('input', (event) => {
            const selectedColor = event.target.value;
            const currentHeaderBgStyle = localStorage.getItem('headerBackgroundStyle') || 'solid';

            if (currentHeaderBgStyle === 'solid') {
                document.documentElement.style.setProperty('--header-background-color', selectedColor);
                localStorage.setItem('headerBackgroundColor', selectedColor);
            } else {
                document.documentElement.style.setProperty('--header-gradient-start-color', selectedColor);
                localStorage.setItem('headerGradientStartColor', selectedColor);
            }
        });

        // Apply saved color on load
        const savedHeaderColor = localStorage.getItem('headerBackgroundColor');
        if (savedHeaderColor) {
            document.documentElement.style.setProperty('--header-background-color', savedHeaderColor);
            headerBgColorPicker.value = savedHeaderColor; // Update picker to show saved color
        }

        const savedHeaderGradientStartColor = localStorage.getItem('headerGradientStartColor');
        if (savedHeaderGradientStartColor) {
            document.documentElement.style.setProperty('--header-gradient-start-color', savedHeaderGradientStartColor);
        }
    }

    // Header Gradient Style Selector functionality
    const headerGradientStyleSelector = document.getElementById('header-gradient-style-selector');

    const applyHeaderBackgroundStyle = (style) => {
        headerElement.classList.remove('header-gradient-blue-purple', 'header-gradient-green-teal');
        document.documentElement.style.removeProperty('--header-background-color'); // Clear solid color if gradient

        if (style === 'solid') {
            const savedColor = localStorage.getItem('headerBackgroundColor') || '#ffffff';
            document.documentElement.style.setProperty('--header-background-color', savedColor);
            if (headerBgColorPicker) headerBgColorPicker.value = savedColor;
        } else {
            headerElement.classList.add(style);
            const savedGradientStartColor = localStorage.getItem('headerGradientStartColor') || (headerBgColorPicker ? headerBgColorPicker.value : '#007bff');
            document.documentElement.style.setProperty('--header-gradient-start-color', savedGradientStartColor);
            if (headerBgColorPicker) headerBgColorPicker.value = savedGradientStartColor;
        }
        localStorage.setItem('headerBackgroundStyle', style);
    };

    if (headerGradientStyleSelector && headerElement) {
        headerGradientStyleSelector.addEventListener('change', (event) => {
            applyHeaderBackgroundStyle(event.target.value);
        });

        // Apply saved header background style on load
        const savedHeaderBgStyle = localStorage.getItem('headerBackgroundStyle');
        if (savedHeaderBgStyle) {
            headerGradientStyleSelector.value = savedHeaderBgStyle;
            applyHeaderBackgroundStyle(savedHeaderBgStyle);
        }
    }
});

// Page transition logic
document.addEventListener('DOMContentLoaded', () => {
    // Add fade-in class to body on load
    document.body.classList.add('fade-in');

    const navLinks = document.querySelectorAll('nav ul li a');
    const ctaButtons = document.querySelectorAll('.cta-button');

    const allTransitionLinks = [...navLinks, ...ctaButtons];

    allTransitionLinks.forEach(link => {
        link.addEventListener('click', (event) => {
            const targetUrl = link.href;

            // Only apply transition for internal links to different pages
            // and exclude links that are just anchors on the same page or the donate button if it doesn't navigate
            if (targetUrl && targetUrl !== '#' && !link.classList.contains('donate-button') && targetUrl !== window.location.href.split('#')[0]) {
                event.preventDefault(); // Prevent default navigation
                document.body.classList.remove('fade-in'); // Remove fade-in if present
                document.body.classList.add('fade-out'); // Add fade-out class

                setTimeout(() => {
                    window.location.href = targetUrl; // Navigate after fade-out
                }, 1000); // Match this duration with the CSS transition duration (1s)
            }
        });
    });

    // Clipart Tool Functionality
    const clipartTool = document.getElementById('clipart-tool');
    const clipartUrlInput = document.getElementById('clipart-url');
    const addClipartBtn = document.getElementById('add-clipart-btn');
    const clipartList = document.getElementById('clipart-list');

    // Text Customization Tool Functionality
    const textCustomizationTool = document.getElementById('text-customization-tool');
    const textColorPicker = document.getElementById('text-color-picker');
    const fontSizeSelector = document.getElementById('font-size-selector');
    const boldBtn = document.getElementById('bold-btn');
    const italicBtn = document.getElementById('italic-btn');
    const underlineBtn = document.getElementById('underline-btn');
    const alignLeftBtn = document.getElementById('align-left-btn');
    const alignCenterBtn = document.getElementById('align-center-btn');
    const alignRightBtn = document.getElementById('align-right-btn');
    const alignJustifyBtn = document.getElementById('align-justify-btn');
    const saveTextChangesBtn = document.getElementById('save-text-changes-btn'); // New button

    let activeEditableElement = null;

    // Make developer tools visible for developer
    if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
        if (clipartTool) clipartTool.style.display = 'flex';
        if (textCustomizationTool) textCustomizationTool.style.display = 'flex';
    }

    // Text Customization Tool: Make visible only on focus
    if (textCustomizationTool) textCustomizationTool.style.display = 'none'; // Hide by default on load

    // --- Clipart Tool Logic (rest remains the same) ---

    let activeClipart = null;
    let initialX;
    let initialY;
    let xOffset = 0;
    let yOffset = 0;

    const saveClipartData = () => {
        const clipartData = [];
        document.querySelectorAll('.draggable-clipart').forEach(clipart => {
            clipartData.push({
                id: clipart.id,
                src: clipart.querySelector('img').src,
                x: clipart.style.left,
                y: clipart.style.top,
                locked: clipart.classList.contains('locked')
            });
        });
        localStorage.setItem('clipartItems', JSON.stringify(clipartData));
    };

    const loadClipartData = () => {
        const savedClipart = JSON.parse(localStorage.getItem('clipartItems') || '[]');
        savedClipart.forEach(data => {
            createClipartElement(data.src, data.id, data.x, data.y, data.locked);
        });
    };

    const createClipartElement = (src, id, x = '0px', y = '0px', locked = false) => {
        const clipartContainer = document.createElement('div');
        clipartContainer.className = 'draggable-clipart';
        clipartContainer.id = id || `clipart-${Date.now()}`;
        clipartContainer.style.left = x;
        clipartContainer.style.top = y;
        if (locked) {
            clipartContainer.classList.add('locked');
        }

        const img = document.createElement('img');
        img.src = src;
        img.alt = 'Clipart';
        clipartContainer.appendChild(img);

        const controls = document.createElement('div');
        controls.className = 'clipart-controls';

        const lockBtn = document.createElement('button');
        lockBtn.textContent = locked ? 'Unlock' : 'Lock';
        lockBtn.addEventListener('click', (e) => {
            e.stopPropagation(); // Prevent dragging when clicking lock button
            clipartContainer.classList.toggle('locked');
            lockBtn.textContent = clipartContainer.classList.contains('locked') ? 'Unlock' : 'Lock';
            saveClipartData();
        });
        controls.appendChild(lockBtn);

        const deleteBtn = document.createElement('button');
        deleteBtn.textContent = 'X';
        deleteBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            clipartContainer.remove();
            saveClipartData();
        });
        controls.appendChild(deleteBtn);

        clipartContainer.appendChild(controls);

        document.body.appendChild(clipartContainer);

        clipartContainer.addEventListener('mousedown', dragStart);
        clipartContainer.addEventListener('touchstart', dragStart, { passive: false });
    };

    const dragStart = (e) => {
        if (e.target.closest('.draggable-clipart') && !e.target.closest('.draggable-clipart').classList.contains('locked')) {
            activeClipart = e.target.closest('.draggable-clipart');
            if (e.type === 'touchstart') {
                initialX = e.touches[0].clientX - xOffset;
                initialY = e.touches[0].clientY - yOffset;
            } else {
                initialX = e.clientX - xOffset;
                initialY = e.clientY - yOffset;
            }
            xOffset = e.clientX - activeClipart.getBoundingClientRect().left;
            yOffset = e.clientY - activeClipart.getBoundingClientRect().top;

            if (activeClipart) {
                activeClipart.style.transition = 'none'; // Disable transition during drag
            }

            document.addEventListener('mouseup', dragEnd);
            document.addEventListener('mousemove', drag);
            document.addEventListener('touchend', dragEnd);
            document.addEventListener('touchmove', drag, { passive: false });
        }
    };

    const drag = (e) => {
        if (activeClipart) {
            e.preventDefault();
            let currentX;
            let currentY;

            if (e.type === 'touchmove') {
                currentX = e.touches[0].clientX - initialX;
                currentY = e.touches[0].clientY - initialY;
            } else {
                currentX = e.clientX - initialX;
                currentY = e.clientY - initialY;
            }

            activeClipart.style.left = `${currentX - xOffset}px`;
            activeClipart.style.top = `${currentY - yOffset}px`;
        }
    };

    const dragEnd = () => {
        if (activeClipart) {
            activeClipart.style.transition = ''; // Re-enable transition
            saveClipartData();
            activeClipart = null;
        }
        document.removeEventListener('mouseup', dragEnd);
        document.removeEventListener('mousemove', drag);
        document.removeEventListener('touchend', dragEnd);
        document.removeEventListener('touchmove', drag);
    };

    if (addClipartBtn) {
        addClipartBtn.addEventListener('click', () => {
            const imageUrl = clipartUrlInput.value;
            if (imageUrl) {
                createClipartElement(imageUrl);
                clipartUrlInput.value = ''; // Clear input
                saveClipartData();
            }
        });
    }

    // Load clipart when the page loads
    loadClipartData();

    // --- Text Customization Logic ---

    document.querySelectorAll('.editable-text').forEach(element => {
        element.addEventListener('focus', () => {
            activeEditableElement = element;
            if (textCustomizationTool) textCustomizationTool.style.display = 'flex'; // Show tool on focus
            // Load saved styles for the focused element into the tool
            textColorPicker.value = element.style.color ? rgbToHex(element.style.color) : '#343a40';
            fontSizeSelector.value = element.style.fontSize || 'default';

            // Load font family correctly
            const savedStyles = JSON.parse(localStorage.getItem(`textStyles-${element.id}`) || '{}');
            fontStyleSelector.value = savedStyles.fontFamily || 'default';

            updateTextStyleButtons(element);
            updateTextAlignButtons(element);
        });
        element.addEventListener('blur', () => {
            // Add a small delay to allow button clicks to register before hiding
            setTimeout(() => {
                if (!document.activeElement || !textCustomizationTool.contains(document.activeElement)) {
                    if (textCustomizationTool) textCustomizationTool.style.display = 'none'; // Hide tool on blur if focus is not within the tool
                }
            }, 100);
            activeEditableElement = null; // Clear active element when focus is lost
        });

        // Apply saved styles on load
        loadTextStyles(element);
    });

    textColorPicker.addEventListener('input', (event) => {
        if (activeEditableElement) {
            activeEditableElement.style.color = event.target.value;
            // Save is now handled by the button, so no saveTextStyles here
        }
    });

    fontSizeSelector.addEventListener('change', (event) => {
        if (activeEditableElement) {
            const size = event.target.value;
            switch (size) {
                case 'small': activeEditableElement.style.fontSize = '0.8em'; break;
                case 'medium': activeEditableElement.style.fontSize = '1em'; break;
                case 'large': activeEditableElement.style.fontSize = '1.2em'; break;
                case 'x-large': activeEditableElement.style.fontSize = '1.5em'; break;
                case 'default':
                default: activeEditableElement.style.fontSize = ''; break;
            }
            // Save is now handled by the button, so no saveTextStyles here
        }
    });

    // Event listener for font style selector
    fontStyleSelector.addEventListener('change', (event) => {
        if (activeEditableElement) {
            const style = event.target.value;
            let fontFamily = 'var(--font-family-default-body)'; // Default to body font
            switch (style) {
                case 'serif': fontFamily = 'var(--font-family-serif)'; break;
                case 'monospace': fontFamily = 'var(--font-family-monospace)'; break;
                case 'default':
                default: fontFamily = 'var(--font-family-default-body)'; break; // Use body font for default
            }
            activeEditableElement.style.fontFamily = fontFamily;
            // Save is now handled by the button, so no saveTextStyles here
        }
    });

    boldBtn.addEventListener('click', () => applyTextStyle('bold', boldBtn));
    italicBtn.addEventListener('click', () => applyTextStyle('italic', italicBtn));
    underlineBtn.addEventListener('click', () => applyTextStyle('underline', underlineBtn));

    alignLeftBtn.addEventListener('click', () => applyTextAlign('justifyLeft', alignLeftBtn));
    alignCenterBtn.addEventListener('click', () => applyTextAlign('justifyCenter', alignCenterBtn));
    alignRightBtn.addEventListener('click', () => applyTextAlign('justifyRight', alignRightBtn));
    alignJustifyBtn.addEventListener('click', () => applyTextAlign('justifyFull', alignJustifyBtn));

    // New Save Changes Button Listener
    if (saveTextChangesBtn) {
        saveTextChangesBtn.addEventListener('click', () => {
            if (activeEditableElement) {
                saveTextStyles(activeEditableElement);
                // Optionally, provide user feedback that changes are saved
                alert('Text changes saved!');
            }
        });
    }

    function applyTextStyle(style, button) {
        if (activeEditableElement) {
            document.execCommand(style, false, null);
            button.classList.toggle('active');
            // Save is now handled by the button, so no saveTextStyles here
        }
    }

    function applyTextAlign(alignCommand, button) {
        if (activeEditableElement) {
            document.execCommand(alignCommand, false, null);
            updateTextAlignButtons(activeEditableElement, button);
            // Save is now handled by the button, so no saveTextStyles here
        }
    }

    function updateTextStyleButtons(element) {
        boldBtn.classList.toggle('active', document.queryCommandState('bold'));
        italicBtn.classList.toggle('active', document.queryCommandState('italic'));
        underlineBtn.classList.toggle('active', document.queryCommandState('underline'));
    }

    function updateTextAlignButtons(element, clickedButton = null) {
        [alignLeftBtn, alignCenterBtn, alignRightBtn, alignJustifyBtn].forEach(btn => {
            btn.classList.remove('active');
        });

        if (clickedButton) {
            clickedButton.classList.add('active');
        } else {
            // Check current alignment and set active button on focus
            const computedStyle = window.getComputedStyle(element);
            const textAlign = computedStyle.textAlign;
            if (textAlign === 'left') alignLeftBtn.classList.add('active');
            else if (textAlign === 'center') alignCenterBtn.classList.add('active');
            else if (textAlign === 'right') alignRightBtn.classList.add('active');
            else if (textAlign === 'justify') alignJustifyBtn.classList.add('active');
        }
    }

    function saveTextStyles(element) {
        if (!element.id) return; // Only save if element has an ID

        const styles = {
            color: element.style.color,
            fontSize: element.style.fontSize,
            fontFamily: element.style.fontFamily,
            // execCommand states are not directly stored in element.style, need to check
            // We need to re-query the state *at the time of save* for bold, italic, underline.
            // This is a common challenge with execCommand and persistence.
            bold: element.style.fontWeight === 'bold' || document.queryCommandState('bold'),
            italic: element.style.fontStyle === 'italic' || document.queryCommandState('italic'),
            underline: element.style.textDecoration === 'underline' || document.queryCommandState('underline'),
            textAlign: element.style.textAlign || window.getComputedStyle(element).textAlign
        };
        localStorage.setItem(`textStyles-${element.id}`, JSON.stringify(styles));
    }

    function loadTextStyles(element) {
        if (!element.id) return; // Only load if element has an ID

        const savedStyles = JSON.parse(localStorage.getItem(`textStyles-${element.id}`) || '{}');

        if (savedStyles.color) element.style.color = savedStyles.color;
        if (savedStyles.fontSize) element.style.fontSize = savedStyles.fontSize;
        if (savedStyles.fontFamily) element.style.fontFamily = savedStyles.fontFamily;

        // Apply bold, italic, underline - more robust loading needed for execCommand styles
        if (savedStyles.bold) element.style.fontWeight = 'bold';
        else element.style.fontWeight = ''; // Reset if not bold
        if (savedStyles.italic) element.style.fontStyle = 'italic';
        else element.style.fontStyle = ''; // Reset if not italic
        if (savedStyles.underline) element.style.textDecoration = 'underline';
        else element.style.textDecoration = ''; // Reset if not underline

        if (savedStyles.textAlign) element.style.textAlign = savedStyles.textAlign;
    }

    // Helper to convert RGB to Hex for color picker display
    function rgbToHex(rgb) {
        if (!rgb || rgb.indexOf('rgb') === -1) return rgb; // Already hex or invalid
        const rgbArray = rgb.match(/\d+/g).map(Number);
        return `#${((1 << 24) + (rgbArray[0] << 16) + (rgbArray[1] << 8) + rgbArray[2]).toString(16).slice(1)}`;
    }
});
