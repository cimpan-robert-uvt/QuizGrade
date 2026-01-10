document.addEventListener('DOMContentLoaded', function () {
    const container = document.getElementById('questions-container');
    const addBtn = document.getElementById('addQuestionBtn');
    const quizDataEl = document.getElementById('quiz-data');
    let quizData = null;

    if (quizDataEl) {
        try {
            quizData = JSON.parse(quizDataEl.textContent);
        } catch (err) {
            console.error('Unable to parse quiz data JSON', err);
        }
    }

    // 1. Initialize Global Counter
    // We start at 0 and increment for every new question added to ensure unique DOM IDs.
    let questionDOMId = 0;

    // 2. Main Function to Create a Question
    window.addQuestion = function (data = null) {
        questionDOMId++;
        const qId = questionDOMId;

        // Default Values (New Question vs. Existing Data)
        const qText = data ? data.text : '';
        const qType = data ? data.type : 'single'; // Default to single choice
        const qTags = data ? data.tags : '';
        const dbId = data ? data.id : ''; // Only exists if editing

        const card = document.createElement('div');
        card.classList.add('question-card', 'shadow-sm');
        card.setAttribute('id', `question-card-${qId}`);

        card.innerHTML = `
            <input type="hidden" name="question_db_id_${qId}" value="${dbId}">
            
            <div class="row g-3">
                <div class="col-md-8">
                    <input type="text" name="question_text_${qId}" class="form-control question-text" value="${qText}" required placeholder="Type your question here...">
                </div>
                <div class="col-md-4">
                    <select name="question_type_${qId}" class="form-select" onchange="toggleQuestionType(${qId}, this.value)">
                        <option value="single" ${qType === 'single' ? 'selected' : ''}>Single correct answer</option>
                        <option value="multiple" ${qType === 'multiple' ? 'selected' : ''}>Multiple correct answers</option>
                        <option value="text" ${qType === 'text' ? 'selected' : ''}>Text answer</option>
                    </select>
                </div>
            </div>

            <div id="choices_container_${qId}" class="choices-container ${qType === 'text' ? 'hidden' : ''}">
                <label class="form-label small text-muted text-uppercase fw-bold">Answer Choices</label>
                <div id="choices_list_${qId}"></div>
                <button type="button" class="btn btn-sm btn-outline-primary mt-2" onclick="addChoice(${qId})">+ Add choice</button>
            </div>

            <div id="tags_container_${qId}" class="choices-container ${qType !== 'text' ? 'hidden' : ''}">
                <label class="form-label small text-muted text-uppercase fw-bold">Keywords / Tags</label>
                <input type="text" name="tags_${qId}" class="form-control" value="${qTags}" placeholder="e.g. gravity, newton, force (comma separated)">
                <div class="form-text">Students answers matching these keywords can be auto-graded (Future feature).</div>
            </div>

            <button type="button" class="btn btn-sm btn-remove-question" onclick="removeQuestion(${qId})">
                    🗑 Remove
                </button>
        `;

        container.appendChild(card);

        // Clear validation errors when user edits question text
        const qTextInput = card.querySelector(`input[name="question_text_${qId}"]`);
        if (qTextInput) {
            qTextInput.addEventListener('input', function () {
                this.setCustomValidity('');
            });
        }

        // Populate Choices if they exist, otherwise add blank choices based on type
        if (data && data.choices && data.choices.length > 0) {
            data.choices.forEach(c => addChoice(qId, c));
        } else if (!data && qType !== 'text') {
            // For single choice: 2 blanks; for multiple: 3 blanks
            const numBlanks = qType === 'multiple' ? 3 : 2;
            for (let i = 0; i < numBlanks; i++) {
                addChoice(qId);
            }
        }
    };

    // 3. Function to Add a Choice Field
    window.addChoice = function (qId, data = null) {
        const list = document.getElementById(`choices_list_${qId}`);
        const cIndex = list.children.length + 1; // Unique index for this question's choices

        // Determine input type (Radio vs Checkbox) based on the dropdown
        const typeSelect = document.querySelector(`select[name="question_type_${qId}"]`);
        const inputType = (typeSelect && typeSelect.value === 'multiple') ? 'checkbox' : 'radio';

        const cText = data ? data.text : '';
        const cDbId = data ? data.id : '';
        const isChecked = (data && data.is_correct) ? 'checked' : '';

        const choiceDiv = document.createElement('div');
        choiceDiv.className = 'input-group choice-item';

        choiceDiv.innerHTML = `
            <input type="hidden" name="choice_db_id_${qId}_${cIndex}" value="${cDbId}">
            <div class="input-group-text bg-white">
                <input class="form-check-input mt-0 pointer choice-checkbox" type="${inputType}" name="correct_${qId}" value="${cIndex}" ${isChecked}>
            </div>
            <input type="text" name="choice_${qId}_${cIndex}" class="form-control choice-text" value="${cText}" placeholder="Option ${cIndex}">
            <button type="button" class="btn btn-outline-danger" onclick="this.parentElement.remove()">×</button>
        `;
        list.appendChild(choiceDiv);

        // Clear validation errors when user edits choice text or selects correct answer
        const choiceInput = choiceDiv.querySelector('input.choice-text');
        const radioCheckbox = choiceDiv.querySelector('input[type="radio"], input[type="checkbox"]');

        if (choiceInput) {
            choiceInput.addEventListener('input', function () {
                this.setCustomValidity('');
            });
        }

        if (radioCheckbox) {
            radioCheckbox.addEventListener('change', function () {
                // Clear validation on all radios/checkboxes in the group
                const groupName = this.name;
                document.querySelectorAll(`input[name="${groupName}"]`).forEach(el => {
                    el.setCustomValidity('');
                });
            });
        }
    };

    // 4. Function to Switch Types
    window.toggleQuestionType = function (qId, type) {
        const choicesContainer = document.getElementById(`choices_container_${qId}`);
        const tagsContainer = document.getElementById(`tags_container_${qId}`);
        const choicesList = document.getElementById(`choices_list_${qId}`);

        if (type === 'text') {
            choicesContainer.classList.add('hidden');
            tagsContainer.classList.remove('hidden');
        } else {
            choicesContainer.classList.remove('hidden');
            tagsContainer.classList.add('hidden');

            // Switch all existing choice inputs to Radio or Checkbox
            const inputs = choicesContainer.querySelectorAll('input[type="radio"], input[type="checkbox"]');
            inputs.forEach(input => input.type = (type === 'single') ? 'radio' : 'checkbox');

            // Add choices if switching to multiple and there are fewer than 3
            if (type === 'multiple' && choicesList) {
                const currentChoices = choicesList.children.length;
                for (let i = currentChoices; i < 3; i++) {
                    addChoice(qId);
                }
            }
        }
    };

    // 5. Helper to Remove Question
    window.removeQuestion = function (qId) {
        const card = document.getElementById(`question-card-${qId}`);
        if (card) card.remove();
    };

    // 6. INITIALIZATION LOGIC & FORM VALIDATION
    // Validate form before submission
    window.validateQuiz = function () {
        const form = document.getElementById('quizForm');
        const quizTitle = form.querySelector('input[name="title"]').value.trim();
        const questionCards = document.querySelectorAll('[id^="question-card-"]');

        // Check for at least one question
        if (questionCards.length === 0) {
            alert('Add at least one question before saving.');
            return false;
        }

        // Validate each question
        for (const card of questionCards) {
            const cardId = card.id.replace('question-card-', '');
            const qText = card.querySelector(`input[name="question_text_${cardId}"]`);
            const qType = card.querySelector(`select[name="question_type_${cardId}"]`);
            const choicesList = card.querySelector(`#choices_list_${cardId}`);

            // Check question text
            if (!qText.value.trim()) {
                qText.focus();
                qText.setCustomValidity('Question text is required.');
                qText.reportValidity();
                return false;
            }
            qText.setCustomValidity('');

            // Check minimum choices for non-text questions
            if (qType.value !== 'text') {
                if (!choicesList) {
                    console.error(`Choices list not found for question ${cardId}`);
                    return false;
                }

                const allChoiceInputs = Array.from(choicesList.querySelectorAll('input.choice-text'));
                const choiceInputs = allChoiceInputs.filter(input => input.value.trim());

                console.log(`Question ${cardId} (${qType.value}): Found ${allChoiceInputs.length} total choice inputs, ${choiceInputs.length} with content`);

                const minRequired = qType.value === 'single' ? 2 : 3;
                if (choiceInputs.length < minRequired) {
                    if (allChoiceInputs.length > 0) {
                        allChoiceInputs[0].focus();
                        allChoiceInputs[0].setCustomValidity(`Need at least ${minRequired} non-empty choices. Found: ${choiceInputs.length}`);
                        allChoiceInputs[0].reportValidity();
                    }
                    return false;
                }

                // For single choice, check that at least 1 is selected
                if (qType.value === 'single') {
                    const radioName = `correct_${cardId}`;
                    const radios = Array.from(choicesList.querySelectorAll(`input[name="${radioName}"]`));
                    const selectedRadio = radios.find(rb => rb.checked);

                    if (!selectedRadio) {
                        if (radios.length > 0) {
                            radios[0].focus();
                            radios[0].setCustomValidity('Select at least 1 correct answer.');
                            radios[0].reportValidity();
                        }
                        return false;
                    }
                    // Reset custom validity for radios if validation passes
                    radios.forEach(rb => rb.setCustomValidity(''));
                }

                // For multiple choice, check that at least 2 are selected
                if (qType.value === 'multiple') {
                    const checkboxName = `correct_${cardId}`;
                    const checkboxes = Array.from(choicesList.querySelectorAll(`input[name="${checkboxName}"]`));
                    const selectedCheckboxes = checkboxes.filter(cb => cb.checked);

                    if (selectedCheckboxes.length < 2) {
                        if (checkboxes.length > 0) {
                            checkboxes[0].focus();
                            checkboxes[0].setCustomValidity('Select at least 2 correct answers for multiple choice.');
                            checkboxes[0].reportValidity();
                        }
                        return false;
                    }
                    // Reset custom validity for checkboxes if validation passes
                    checkboxes.forEach(cb => cb.setCustomValidity(''));
                }

                // Reset custom validity for all choices if validation passes
                choiceInputs.forEach(input => input.setCustomValidity(''));
            }
        }

        return true;
    };

    // Attach validation to form submission
    const quizForm = document.getElementById('quizForm');
    if (quizForm) {
        quizForm.addEventListener('submit', function (e) {
            if (!validateQuiz()) {
                e.preventDefault();
                return false;
            }
        });
    }

    // Initialize form state from server-provided JSON (for error re-renders) or add a blank question
    const initialQuestions = quizData && Array.isArray(quizData.questions) ? quizData.questions : [];

    if (quizData && quizData.title) {
        const titleInput = document.querySelector('input[name="title"]');
        if (titleInput) {
            titleInput.value = quizData.title;
        }
    }

    if (initialQuestions.length > 0) {
        initialQuestions.forEach(q => addQuestion(q));
    } else {
        addQuestion();
    }

    // Attach click handler for manual add
    if (addBtn) {
        addBtn.addEventListener('click', () => addQuestion());
    }
});