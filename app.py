import streamlit as st
import json
import random
import string
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="Уни Приложение",
    page_icon="❓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .quiz-container {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
    .correct-answer {
        background-color: #d4edda;
        padding: 10px;
        border-radius: 5px;
        border-left: 4px solid #28a745;
    }
    .wrong-answer {
        background-color: #f8d7da;
        padding: 10px;
        border-radius: 5px;
        border-left: 4px solid #dc3545;
    }
    .question-title {
        font-size: 18px;
        font-weight: bold;
        color: #1f77b4;
        margin: 15px 0;
    }
    </style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Quiz module
# ---------------------------------------------------------------------------

def load_and_clean_questions(filename):
    """Load questions, validate, and remove duplicates."""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
        raw_questions = data.get('questions', [])
    except FileNotFoundError:
        st.error(f"Файлът '{filename}' не е намерен.")
        return None
    except json.JSONDecodeError:
        st.error(f"Грешка при четене на JSON от '{filename}'. Проверете синтаксиса.")
        return None

    # Remove duplicates
    seen = set()
    unique_questions = []
    duplicates = 0
    for q in raw_questions:
        q_text = q.get('question', '')
        if q_text and q_text not in seen:
            seen.add(q_text)
            unique_questions.append(q)
        else:
            duplicates += 1

    if duplicates:
        st.info(f"ℹ️ Премахнати са {duplicates} дублирани въпроса.")

    # Validate
    valid = True
    for i, q in enumerate(unique_questions):
        options = q.get('options', [])
        answer = q.get('answer')
        if not isinstance(options, list) or len(options) < 2:
            st.error(f"Грешка във въпрос #{i+1}: 'options' трябва да е списък с поне 2 опции.")
            valid = False
        if not isinstance(answer, int):
            st.error(f"Грешка във въпрос #{i+1}: 'answer' трябва да е цяло число.")
            valid = False
        elif answer < 0 or answer >= len(options):
            st.error(f"Грешка във въпрос #{i+1}: 'answer' е {answer}, но трябва да е между 0 и {len(options)-1}.")
            valid = False

    if not valid:
        return None

    return unique_questions

def get_letter_for_index(idx):
    """Return letter for index (0->A, 25->Z)."""
    return string.ascii_uppercase[idx]

def initialize_quiz_state():
    """Initialize quiz session state."""
    if 'quiz_started' not in st.session_state:
        st.session_state.quiz_started = False
    if 'current_question' not in st.session_state:
        st.session_state.current_question = 0
    if 'score' not in st.session_state:
        st.session_state.score = 0
    if 'selected_questions' not in st.session_state:
        st.session_state.selected_questions = []
    if 'answers' not in st.session_state:
        st.session_state.answers = []
    if 'shuffled_indices' not in st.session_state:
        st.session_state.shuffled_indices = []
    if 'waiting_next' not in st.session_state:
        st.session_state.waiting_next = False
    if 'current_result' not in st.session_state:
        st.session_state.current_result = None

def run_quiz_app():
    st.title("📝 Quiz Приложение с Визуализация")
    st.markdown("---")

    initialize_quiz_state()

    # Sidebar for file selection
    with st.sidebar:
        st.header("⚙️ Настройки на теста")

        # File selection
        json_files = list(Path("").glob("*.json"))
        json_files = [f for f in json_files if "question" in f.name.lower()]

        if json_files:
            selected_file = st.selectbox(
                "Изберете JSON файл с въпроси:",
                [f.name for f in json_files],
                index=0
            )
            questions_file = selected_file
        else:
            questions_file = st.text_input(
                "Въведете пътя до JSON файл:",
                value="questions.json"
            )

        # Number of questions
        num_questions = st.slider(
            "Брой въпроси за теста:",
            min_value=5,
            max_value=100,
            value=50,
            step=5
        )

        # Load questions button
        load_btn = st.button("📂 Зареди въпроси", use_container_width=True)
        load_all_btn = st.button("📚 Зареди всички въпроси", use_container_width=True)

    # Main content
    if load_btn or load_all_btn or 'questions' in st.session_state:
        if load_btn or load_all_btn:
            questions = load_and_clean_questions(questions_file)
            if questions:
                st.session_state.questions = questions
                st.session_state.use_all_questions = load_all_btn
                st.session_state.quiz_started = False
                st.session_state.current_question = 0
                st.session_state.score = 0
                st.session_state.answers = []
                st.session_state.shuffled_indices = []
                st.session_state.waiting_next = False
                st.session_state.current_result = None
                st.rerun()

        if 'questions' in st.session_state:
            questions = st.session_state.questions
            st.success(f"✅ Заредени са {len(questions)} въпроса")
            if st.session_state.get('use_all_questions', False):
                st.info("ℹ️ Режим: ще се използват всички въпроси.")

            # Start quiz button
            col1, col2, col3 = st.columns([1, 1, 1])
            with col1:
                if st.button("🚀 Начало на теста", use_container_width=True):
                    st.session_state.quiz_started = True
                    st.session_state.current_question = 0
                    st.session_state.score = 0
                    st.session_state.answers = []
                    st.session_state.shuffled_indices = []
                    st.session_state.waiting_next = False
                    st.session_state.current_result = None

                    # Select questions based on mode
                    if st.session_state.get('use_all_questions', False):
                        st.session_state.selected_questions = questions[:]
                    elif len(questions) > num_questions:
                        st.session_state.selected_questions = random.sample(questions, num_questions)
                    else:
                        st.session_state.selected_questions = questions[:]

                    random.shuffle(st.session_state.selected_questions)
                    st.rerun()

            if st.session_state.quiz_started:
                selected_questions = st.session_state.selected_questions
                current_idx = st.session_state.current_question

                if current_idx < len(selected_questions):
                    # Progress bar
                    progress = current_idx / len(selected_questions)
                    st.progress(progress)
                    st.caption(f"Въпрос {current_idx + 1} от {len(selected_questions)}")

                    # Display current question
                    q = selected_questions[current_idx]
                    st.markdown(f"<div class='question-title'>{q['question']}</div>", unsafe_allow_html=True)

                    original_options = q['options']
                    correct_idx_original = q['answer']
                    n_options = len(original_options)

                    # Shuffle options
                    if current_idx not in range(len(st.session_state.shuffled_indices)):
                        indices = list(range(n_options))
                        random.shuffle(indices)
                        st.session_state.shuffled_indices.append(indices)
                    else:
                        indices = st.session_state.shuffled_indices[current_idx]

                    shuffled_options = [original_options[i] for i in indices]
                    correct_idx_shuffled = indices.index(correct_idx_original)

                    # Display options as radio buttons
                    st.subheader("Възможни отговори:")

                    options_with_letters = [f"{get_letter_for_index(i)}) {opt}" for i, opt in enumerate(shuffled_options)]

                    user_choice_text = st.radio(
                        "Изберете отговор:",
                        options=options_with_letters,
                        key=f"radio_{current_idx}",
                        label_visibility="collapsed"
                    )

                    if not st.session_state.waiting_next:
                        if st.button("✅ Потвърди отговор", use_container_width=True, key=f"submit_{current_idx}"):
                            user_choice = options_with_letters.index(user_choice_text)

                            correct_letter = get_letter_for_index(correct_idx_shuffled)
                            correct_text = original_options[correct_idx_original]
                            user_answer_text = shuffled_options[user_choice]
                            explanation = q.get('explanation', '').strip()
                            is_correct = user_choice == correct_idx_shuffled

                            if is_correct:
                                st.session_state.score += 1

                            st.session_state.answers.append({
                                'question': q['question'],
                                'your_answer': user_answer_text,
                                'correct_answer': correct_text,
                                'explanation': explanation,
                                'is_correct': is_correct
                            })

                            st.session_state.current_result = {
                                'is_correct': is_correct,
                                'correct_letter': correct_letter,
                                'correct_text': correct_text,
                                'explanation': explanation
                            }
                            st.session_state.waiting_next = True
                            st.rerun()
                    else:
                        result = st.session_state.current_result or {}
                        if result.get('is_correct'):
                            st.success(f"✓ Правилно! Отговорът е {result.get('correct_letter', '')}) {result.get('correct_text', '')}")
                        else:
                            st.error(f"✗ Грешно! Верният отговор е {result.get('correct_letter', '')}) {result.get('correct_text', '')}")

                        if result.get('explanation'):
                            st.info(f"Обяснение: {result['explanation']}")

                        next_label = "➡️ Следващ въпрос" if current_idx + 1 < len(selected_questions) else "🏁 Покажи резултат"
                        if st.button(next_label, use_container_width=True, key=f"next_{current_idx}"):
                            st.session_state.current_question += 1
                            st.session_state.waiting_next = False
                            st.session_state.current_result = None
                            st.rerun()

                else:
                    # Quiz finished
                    st.balloons()
                    show_results(st.session_state.score, len(selected_questions), st.session_state.answers)

def show_results(score, total, answers):
    """Display final results with visualizations."""
    st.markdown("---")
    st.header("🏆 Резултати от теста")

    # Score display
    percentage = (score / total) * 100

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Верни отговори", score, f"{percentage:.1f}%")
    with col2:
        st.metric("Грешни отговори", total - score, f"{(100-percentage):.1f}%")
    with col3:
        st.metric("Общо въпроси", total)
    with col4:
        st.metric("Процент успех", f"{percentage:.1f}%")

    st.markdown("---")

    # Visualization - Pie chart
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("📊 Разпределение на отговорите")
        import plotly.graph_objects as go

        labels = ['Верни', 'Грешни']
        values = [score, total - score]
        colors = ['#28a745', '#dc3545']

        fig = go.Figure(data=[go.Pie(
            labels=labels,
            values=values,
            marker=dict(colors=colors),
            textinfo='label+percent+value'
        )])
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("📈 Прогрес по въпроси")
        import plotly.graph_objects as go

        correct_count = [a['is_correct'] for a in answers].count(True)
        questions_nums = list(range(1, len(answers) + 1))
        correct_at_position = []
        running_correct = 0

        for ans in answers:
            if ans['is_correct']:
                running_correct += 1
            correct_at_position.append(running_correct)

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            y=correct_at_position,
            x=questions_nums,
            mode='lines+markers',
            name='Кумулативни верни',
            line=dict(color='#28a745', width=3),
            marker=dict(size=8)
        ))
        fig.update_layout(
            xaxis_title='Номер на въпрос',
            yaxis_title='Верни отговори',
            height=400,
            hovermode='x unified'
        )
        st.plotly_chart(fig, use_container_width=True)

    # Wrong answers summary
    wrong_answers = [a for a in answers if not a['is_correct']]

    if wrong_answers:
        st.markdown("---")
        st.subheader("❌ Грешни отговори")
        st.write(f"Всичко грешни отговори: **{len(wrong_answers)}**")

        for i, wa in enumerate(wrong_answers, 1):
            with st.expander(f"Въпрос {i}: {wa['question'][:50]}..."):
                st.markdown(f"<div class='wrong-answer'><b>Вашият отговор:</b> {wa['your_answer']}</div>", unsafe_allow_html=True)
                st.markdown(f"<div class='correct-answer'><b>Верен отговор:</b> {wa['correct_answer']}</div>", unsafe_allow_html=True)
                if wa.get('explanation'):
                    st.caption(f"Обяснение: {wa['explanation']}")
    else:
        st.success("🎉 **Няма грешни отговори! Перфектно!**")

    # Save results button
    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("💾 Запази резултатите", use_container_width=True):
            result_text = f"Резултат: {score}/{total} ({percentage:.1f}%)\n\n"
            result_text += "Грешни отговори:\n"
            for wa in wrong_answers:
                result_text += f"\n- {wa['question']}\n  Ваш: {wa['your_answer']}\n  Верен: {wa['correct_answer']}\n"
                if wa.get('explanation'):
                    result_text += f"  Обяснение: {wa['explanation']}\n"

            # Create downloadable file
            st.download_button(
                label="⬇️ Изтегли резултатите",
                data=result_text,
                file_name="quiz_result.txt",
                mime="text/plain"
            )

    with col2:
        if st.button("🔄 Нов тест", use_container_width=True):
            st.session_state.quiz_started = False
            st.session_state.current_question = 0
            st.session_state.score = 0
            st.session_state.answers = []
            st.session_state.shuffled_indices = []
            st.session_state.waiting_next = False
            st.session_state.current_result = None
            st.rerun()


# ---------------------------------------------------------------------------
# Manchester / line-coding visualizer module
# ---------------------------------------------------------------------------

def build_encoding_figure(bits, bit_duration=1, samples_per_bit=100):
    """
    Построява фигура с Манчестър, MLT-3, BPSK, FSK, NRZ-L, NRZI и ASK
    за подадена двоична редица. Връща matplotlib Figure (без plt.show()).
    """
    n_bits = len(bits)
    total_time = n_bits * bit_duration
    time = np.linspace(0, total_time, n_bits * samples_per_bit)

    # --- Манчестър (IEEE 802.3: 1 = ниско->високо, 0 = високо->ниско) ---
    def manchester(bits):
        signal = []
        for bit in bits:
            half = samples_per_bit // 2
            if bit == 1:
                signal.extend([-1] * half)
                signal.extend([1] * half)
            else:
                signal.extend([1] * half)
                signal.extend([-1] * half)
        return np.array(signal)

    # --- MLT-3 (цикъл 0, +1, 0, -1) ---
    def mlt3(bits):
        levels = [0, 1, 0, -1]
        state_idx = 0
        signal = []
        for bit in bits:
            if bit == 1:
                state_idx = (state_idx + 1) % 4
            signal.extend([levels[state_idx]] * samples_per_bit)
        return np.array(signal)

    # --- BPSK (Binary Phase Shift Keying) ---
    def bpsk(bits, carrier_freq=2):
        nrz_levels = np.repeat([1 if bit == 1 else -1 for bit in bits], samples_per_bit)
        carrier = np.sin(2 * np.pi * carrier_freq * time / bit_duration)
        return nrz_levels * carrier

    # --- ASK (Amplitude Shift Keying) ---
    def ask(bits, carrier_freq=2):
        ask_levels = np.repeat([1 if bit == 1 else 0 for bit in bits], samples_per_bit)
        carrier = np.sin(2 * np.pi * carrier_freq * time / bit_duration)
        return ask_levels * carrier

    # --- FSK (Frequency Shift Keying) ---
    def fsk(bits, freq_0=2, freq_1=5):
        signal = []
        t_bit = np.linspace(0, bit_duration, samples_per_bit, endpoint=False)
        for bit in bits:
            freq = freq_1 if bit == 1 else freq_0
            chunk = np.sin(2 * np.pi * freq * t_bit)
            signal.extend(chunk)
        return np.array(signal)

    # --- NRZ-L (Non-Return to Zero Level): 1 = високо (+1), 0 = ниско (-1) ---
    def nrz_l(bits):
        signal = []
        for bit in bits:
            level = 1 if bit == 1 else -1
            signal.extend([level] * samples_per_bit)
        return np.array(signal)

    # --- NRZI (Non-Return to Zero Inverted): 1 = преход, 0 = без преход, начално ниско (-1) ---
    def nrzi(bits, initial_level=-1):
        signal = []
        current = initial_level
        for bit in bits:
            if bit == 1:
                current = -current
            signal.extend([current] * samples_per_bit)
        return np.array(signal)

    # Генериране на сигналите
    orig_sig = np.repeat(bits, samples_per_bit)
    man_sig = manchester(bits)
    mlt3_sig = mlt3(bits)
    bpsk_sig = bpsk(bits)
    ask_sig = ask(bits)
    fsk_sig = fsk(bits)
    nrz_sig = nrz_l(bits)
    nrzi_sig = nrzi(bits, initial_level=-1)

    # Построяване на графиките (8 реда)
    fig, axs = plt.subplots(8, 1, figsize=(12, 14), sharex=True)
    fig.suptitle(f'Кодиране на редица: {"".join(map(str, bits))}', fontsize=14)

    axs[0].step(time, orig_sig, where='post', linewidth=2, color='black')
    axs[0].set_ylabel('Бит')
    axs[0].set_ylim(-0.2, 1.2)
    axs[0].set_yticks([0, 1])
    axs[0].grid(True, linestyle='--', alpha=0.7)
    axs[0].set_title('Оригинални битове')

    axs[1].plot(time, man_sig, linewidth=2, color='blue')
    axs[1].set_ylabel('Ниво')
    axs[1].set_ylim(-1.2, 1.2)
    axs[1].set_yticks([-1, 0, 1])
    axs[1].grid(True, linestyle='--', alpha=0.7)
    axs[1].set_title('Манчестър (1: ниско→високо, 0: високо→ниско)')

    axs[2].plot(time, mlt3_sig, linewidth=2, color='green')
    axs[2].set_ylabel('Ниво')
    axs[2].set_ylim(-1.2, 1.2)
    axs[2].set_yticks([-1, 0, 1])
    axs[2].grid(True, linestyle='--', alpha=0.7)
    axs[2].set_title('MLT-3 (цикъл 0 → +1 → 0 → -1 → 0...)')

    axs[3].plot(time, bpsk_sig, linewidth=2, color='red')
    axs[3].set_ylabel('Ниво')
    axs[3].set_ylim(-1.2, 1.2)
    axs[3].set_yticks([-1, 0, 1])
    axs[3].grid(True, linestyle='--', alpha=0.7)
    axs[3].set_title('BPSK (Binary Phase Shift Keying)')

    axs[4].plot(time, fsk_sig, linewidth=2, color='brown')
    axs[4].set_ylabel('Ниво')
    axs[4].set_ylim(-1.2, 1.2)
    axs[4].set_yticks([-1, 0, 1])
    axs[4].grid(True, linestyle='--', alpha=0.7)
    axs[4].set_title('Честотна модулация (FSK)')

    axs[5].plot(time, nrz_sig, linewidth=2, color='purple')
    axs[5].set_ylabel('Ниво')
    axs[5].set_ylim(-1.2, 1.2)
    axs[5].set_yticks([-1, 1])
    axs[5].set_yticklabels(['0', '1'])
    axs[5].grid(True, linestyle='--', alpha=0.7)
    axs[5].set_title('NRZ-L (1: +1, 0: -1)')

    axs[6].plot(time, nrzi_sig, linewidth=2, color='orange')
    axs[6].set_ylabel('Ниво')
    axs[6].set_ylim(-1.2, 1.2)
    axs[6].set_yticks([-1, 1])
    axs[6].set_yticklabels(['ниско', 'високо'])
    axs[6].grid(True, linestyle='--', alpha=0.7)
    axs[6].set_title('NRZI (1: преход, 0: без преход, старт ниско)')

    axs[7].plot(time, ask_sig, linewidth=2, color='teal')
    axs[7].set_ylabel('Ниво')
    axs[7].set_xlabel('Време [s]')
    axs[7].set_ylim(-1.2, 1.2)
    axs[7].grid(True, linestyle='--', alpha=0.7)
    axs[7].set_title('ASK (Amplitude Shift Keying)')

    plt.tight_layout()
    return fig

def run_encoding_app():
    st.title("📡 Визуализация на линейно кодиране")
    st.markdown("---")
    st.write(
        "Визуализира Манчестър, MLT-3, BPSK, FSK, NRZ-L, NRZI и ASK "
        "кодиране за подадена двоична редица."
    )

    with st.sidebar:
        st.header("⚙️ Настройки на кодирането")
        bits_input = st.text_input(
            "Двоична редица (само 0 и 1):",
            value="11010010",
            max_chars=32
        )
        plot_btn = st.button("📊 Визуализирай", use_container_width=True)

    if plot_btn:
        bits_input = bits_input.strip()
        if not bits_input:
            st.error("Не сте въвели нищо.")
        elif not all(ch in '01' for ch in bits_input):
            st.error("Грешка: редицата трябва да съдържа само 0 и 1. Пример: 11110000")
        else:
            bits = [int(b) for b in bits_input]
            fig = build_encoding_figure(bits)
            st.pyplot(fig)


# ---------------------------------------------------------------------------
# App entry point
# ---------------------------------------------------------------------------

def main():
    st.sidebar.title("📚 Меню")
    module = st.sidebar.radio(
        "Изберете модул:",
        ["📝 Тест", "📡 Манчестър кодиране"]
    )
    st.sidebar.markdown("---")

    if module == "📝 Тест":
        run_quiz_app()
    else:
        run_encoding_app()

if __name__ == "__main__":
    main()
