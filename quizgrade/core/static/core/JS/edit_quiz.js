document.addEventListener('DOMContentLoaded', function() {
    const container = document.getElementById('questions-container');
    const addBtn = document.getElementById('addQuestionBtn');
    
    // 1. Initialize Global Counter
    // We start at 0 and increment for every new question added to ensure unique DOM IDs.
    let questionDOMId = 0; 

    // 2. Main Function to Create a Question
    window.addQuestion = function(data = null) {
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
                    <input type="text" name="question_text_${qId}" class="form-control" value="${qText}" required placeholder="Type your question here...">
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

        // Populate Choices if they exist, otherwise add 2 blanks (but not for text questions)
        if (data && data.choices && data.choices.length > 0) {
            data.choices.forEach(c => addChoice(qId, c));
        } else if (!data && qType !== 'text') {
            addChoice(qId);
            addChoice(qId);
        }
    };

    // 3. Function to Add a Choice Field
    window.addChoice = function(qId, data = null) {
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
                <input class="form-check-input mt-0 pointer" type="${inputType}" name="correct_${qId}" value="${cIndex}" ${isChecked}>
            </div>
            <input type="text" name="choice_${qId}_${cIndex}" class="form-control" value="${cText}" placeholder="Option ${cIndex}">
            <button type="button" class="btn btn-outline-danger" onclick="this.parentElement.remove()">×</button>
        `;
        list.appendChild(choiceDiv);
    };

    // 4. Function to Switch Types
    window.toggleQuestionType = function(qId, type) {
        const choicesContainer = document.getElementById(`choices_container_${qId}`);
        const tagsContainer = document.getElementById(`tags_container_${qId}`);
        
        if (type === 'text') {
            choicesContainer.classList.add('hidden');
            tagsContainer.classList.remove('hidden');
        } else {
            choicesContainer.classList.remove('hidden');
            tagsContainer.classList.add('hidden');
            
            // Switch all existing choice inputs to Radio or Checkbox
            const inputs = choicesContainer.querySelectorAll('input[type="radio"], input[type="checkbox"]');
            inputs.forEach(input => input.type = (type === 'single') ? 'radio' : 'checkbox');
        }
    };

    // 5. Helper to Remove Question
    window.removeQuestion = function(qId) {
        const card = document.getElementById(`question-card-${qId}`);
        if(card) card.remove();
    };

    // 6. INITIALIZATION LOGIC
    // Read the JSON data from the script tag
    const dataScript = document.getElementById('quiz-data');
    if (dataScript) {
        try {
            const quizData = JSON.parse(dataScript.textContent);
            
            // EDIT MODE: If data exists, populate the form
            if (quizData && quizData.questions) {
                const titleInput = document.querySelector('input[name="title"]');
                if (titleInput) {
                    titleInput.value = quizData.title;
                }
                quizData.questions.forEach(q => addQuestion(q));
            }
        } catch (e) {
            console.error("Error parsing quiz data:", e);
        }
    }

    // Attach click handler for manual add
    if (addBtn) {
        addBtn.addEventListener('click', () => addQuestion());
    }
});
