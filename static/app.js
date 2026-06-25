(() => {
  const sections = ["home", "tests", "resume", "score"];
  const state = { questions: [], currentIndex: 0, answers: [], skills: [] };

  const els = {
    chips: document.getElementById("skill-chips"),
    skillInput: document.getElementById("skill-input"),
    addSkillBtn: document.getElementById("add-skill-btn"),
    generateBtn: document.getElementById("generate-btn"),
    startPracticeBtn: document.getElementById("start-practice-btn"),
    questionsOutput: document.getElementById("questions-output"),
    practicePanel: document.getElementById("practice-panel"),
    practiceProgress: document.getElementById("practice-progress"),
    practiceQuestion: document.getElementById("practice-question"),
    practiceAnswer: document.getElementById("practice-answer"),
    submitAnswerBtn: document.getElementById("submit-answer-btn"),
    practiceFeedback: document.getElementById("practice-feedback"),
    resumeFile: document.getElementById("resume-file"),
    resumeText: document.getElementById("resume-text"),
    extractResumeBtn: document.getElementById("extract-resume-btn"),
    scoreHistory: document.getElementById("score-history"),
    loadingOverlay: document.getElementById("loading-overlay"),
  };

  function setLoading(on) {
    if (els.loadingOverlay) els.loadingOverlay.classList.toggle("d-none", !on);
  }

  function renderChips() {
    if (!els.chips) return;
    els.chips.innerHTML = "";
    state.skills.forEach((skill) => {
      const chip = document.createElement("span");
      chip.className = "skill-chip";
      chip.innerHTML = `<span>${skill}</span>`;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = "×";
      btn.addEventListener("click", () => {
        removeSkill(skill);
      });
      chip.appendChild(btn);
      els.chips.appendChild(chip);
    });
    if (els.generateBtn) {
      els.generateBtn.disabled = (state.skills.length === 0);
    }
  }

  function addSkill(value) {
    const normalized = value.trim();
    if (!normalized || state.skills.includes(normalized) || state.skills.length >= 20) return;
    state.skills.push(normalized);
    renderChips();
  }

  function removeSkill(value) {
    state.skills = state.skills.filter((skill) => skill !== value);
    renderChips();
  }

  function getAllSkills() {
    return [...state.skills];
  }

  function activateSection(section) {
    sections.forEach((name) => {
      const el = document.getElementById(`section-${name}`);
      if (el) el.classList.toggle("d-none", name !== section);
    });
    document.querySelectorAll(".sidebar-link").forEach((link) => {
      link.classList.toggle("active", link.dataset.section === section);
    });
    if (section === "score") loadScoreHistory();
  }

  async function generateQuestions() {
    if (els.generateBtn.disabled) return;
    setLoading(true);
    els.generateBtn.disabled = true;
    try {
      const response = await fetch("/generate", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({ skills: getAllSkills() }),
      });
      const data = await response.json();
      if (!response.ok || data.error) throw new Error(data.error || "Failed to generate questions");
      const toStr = (q) => (typeof q === "string" ? q : q?.question || String(q));
      const technical = (data.technical || []).map(toStr);
      const hr = (data.hr || []).map(toStr);
      state.questions = [...technical, ...hr].map((q, index) => ({
        question: q,
        q_type: index < technical.length ? "technical" : "hr",
      }));
      renderQuestions({ technical, hr });
      els.startPracticeBtn.disabled = state.questions.length === 0;
    } catch (error) {
      renderAlert(els.questionsOutput, error.message, "danger");
    } finally {
      setLoading(false);
      els.generateBtn.disabled = (state.skills.length === 0);
    }
  }

  function renderQuestions(data) {
    if (!els.questionsOutput) return;
    els.questionsOutput.innerHTML = `
      <div class="col-md-6">
        <div class="card h-100"><div class="card-body">
          <h3 class="h5">Technical</h3>
          <ol>${(data.technical || []).map((q) => `<li>${q}</li>`).join("")}</ol>
        </div></div>
      </div>
      <div class="col-md-6">
        <div class="card h-100"><div class="card-body">
          <h3 class="h5">HR</h3>
          <ol>${(data.hr || []).map((q) => `<li>${q}</li>`).join("")}</ol>
        </div></div>
      </div>`;
  }

  function startPractice() {
    state.currentIndex = 0;
    state.answers = [];
    els.practicePanel.classList.remove("d-none");
    renderPracticeQuestion();
  }

  function renderPracticeQuestion() {
    const item = state.questions[state.currentIndex];
    if (!item) return;
    els.practiceProgress.textContent = `Question ${state.currentIndex + 1} of ${state.questions.length}`;
    els.practiceQuestion.textContent = item.question;
    els.practiceAnswer.value = "";
    els.practiceFeedback.innerHTML = "";
    if (state.currentIndex === state.questions.length - 1) {
      els.submitAnswerBtn.textContent = "Finish & Evaluate";
    } else {
      els.submitAnswerBtn.textContent = "Submit Answer";
    }
  }

  async function submitAnswer() {
    if (els.submitAnswerBtn.disabled) return;
    const item = state.questions[state.currentIndex];
    if (!item) return;

    els.submitAnswerBtn.disabled = true;
    try {
      state.answers.push({
        question: item.question,
        answer: els.practiceAnswer.value,
        q_type: item.q_type,
      });

      state.currentIndex += 1;
      if (state.currentIndex < state.questions.length) {
        renderPracticeQuestion();
      } else {
        await finishPractice();
      }
    } finally {
      if (state.currentIndex < state.questions.length) {
        els.submitAnswerBtn.disabled = false;
      }
    }
  }

  async function finishPractice() {
    setLoading(true);
    els.submitAnswerBtn.disabled = true;
    try {
      const response = await fetch("/practice/save", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({ skills: getAllSkills(), answers: state.answers }),
      });
      const data = await response.json();
      if (!response.ok || data.error) throw new Error(data.error || "Saving practice failed");
      els.practicePanel.classList.add("d-none");
      window.location.hash = "score";
    } catch (error) {
      renderAlert(els.practiceFeedback, error.message, "danger");
      els.submitAnswerBtn.disabled = false;
    } finally {
      setLoading(false);
    }
  }

  async function extractResume() {
    if (els.extractResumeBtn.disabled) return;
    els.extractResumeBtn.disabled = true;
    const formData = new FormData();
    if (els.resumeFile.files[0]) formData.append("file", els.resumeFile.files[0]);
    formData.append("paste_text", els.resumeText.value);
    setLoading(true);
    try {
      const response = await fetch("/resume/extract", { method: "POST", body: formData });
      const data = await response.json();
      if (!response.ok || data.error) throw new Error(data.error || "Resume extraction failed");
      state.skills = [];
      (data.skills || []).forEach(addSkill);
      window.location.hash = "home";
    } catch (error) {
      renderAlert(els.questionsOutput || document.body, error.message, "danger");
    } finally {
      setLoading(false);
      els.extractResumeBtn.disabled = false;
    }
  }

  async function loadScoreHistory() {
    if (!els.scoreHistory) return;
    const response = await fetch("/score/history");
    const data = await response.json();
    const sessions = data.sessions || [];
    if (!sessions.length) {
      els.scoreHistory.innerHTML = '<div class="text-muted">No sessions yet.</div>';
      return;
    }
    els.scoreHistory.innerHTML = sessions.map((session, index) => `
      <div class="accordion mb-3" id="session-${session.id}">
        <div class="accordion-item">
          <h2 class="accordion-header" id="heading-${session.id}">
            <button class="accordion-button ${index ? 'collapsed' : ''}" type="button" data-bs-toggle="collapse" data-bs-target="#collapse-${session.id}">
              Session ${session.id} - Avg Score ${session.avg_score}
            </button>
          </h2>
          <div id="collapse-${session.id}" class="accordion-collapse collapse ${index ? '' : 'show'}" data-bs-parent="#session-${session.id}">
            <div class="accordion-body">
              <p><strong>Skills:</strong> ${session.skills.join(", ")}</p>
              ${session.answers.map((answer) => `
                <div class="card mb-2">
                  <div class="card-body">
                    <div><strong>${answer.q_type}</strong> - Score ${answer.score}</div>
                    <div class="mb-2">${answer.question}</div>
                    <div class="text-muted">${answer.feedback}</div>
                  </div>
                </div>
              `).join("")}
            </div>
          </div>
        </div>
      </div>
    `).join("");
  }

  function renderAlert(target, message, type) {
    if (!target) return;
    target.innerHTML = `<div class="alert alert-${type}">${message}</div>`;
  }

  document.addEventListener("hashchange", () => activateSection((location.hash || "#home").slice(1)));
  document.querySelectorAll(".sidebar-link").forEach((link) => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      const section = link.dataset.section;
      history.pushState(null, "", `#${section}`);
      activateSection(section);
      const offcanvas = bootstrap.Offcanvas.getInstance(document.getElementById("mobileSidebar"));
      if (offcanvas) offcanvas.hide();
    });
  });

  els.addSkillBtn?.addEventListener("click", () => {
    addSkill(els.skillInput.value);
    els.skillInput.value = "";
  });
  els.skillInput?.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      els.addSkillBtn.click();
    }
  });
  els.generateBtn?.addEventListener("click", generateQuestions);
  els.startPracticeBtn?.addEventListener("click", startPractice);
  els.submitAnswerBtn?.addEventListener("click", submitAnswer);
  els.extractResumeBtn?.addEventListener("click", extractResume);

  renderChips();
  activateSection((location.hash || "#home").slice(1));
})();
