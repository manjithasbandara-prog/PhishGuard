import { useState } from "react";
import { BookOpenCheck } from "lucide-react";

export default function Learn({ t }) {
  const [questionIndex, setQuestionIndex] = useState(0);
  const [answer, setAnswer] = useState(null);
  const [score, setScore] = useState(0);
  const [complete, setComplete] = useState(false);
  const questions = t.learn.questions;
  const question = questions[questionIndex];

  function checkAnswer(event) {
    event.preventDefault();
    if (answer === null) return;
    if (answer === question.answer) setScore((previous) => previous + 1);
    setComplete(true);
  }

  function nextQuestion() {
    if (questionIndex === questions.length - 1) {
      setQuestionIndex(questions.length);
      return;
    }
    setQuestionIndex((previous) => previous + 1);
    setAnswer(null);
    setComplete(false);
  }

  function restartQuiz() {
    setQuestionIndex(0);
    setAnswer(null);
    setScore(0);
    setComplete(false);
  }

  return (
    <main className="page-wrap feature-page learn-page">
      <header className="feature-page-heading">
        <p className="eyebrow"><BookOpenCheck size={14} /> {t.nav.learn}</p>
        <h1>{t.learn.title}</h1>
        <p className="page-subtitle">{t.learn.copy}</p>
      </header>
      <section className="feature-panel">
        <h2>{t.learn.tipsTitle}</h2>
        <div className="learn-tip-grid">
          {t.learn.tips.map(([title, copy], index) => (
            <article className="learn-tip-card" key={`tip-${index}`}>
              <h3>{title}</h3>
              <p>{copy}</p>
            </article>
          ))}
        </div>
      </section>
      <section className="feature-panel clicked-checklist">
        <h2>{t.learn.clickedTitle}</h2>
        <ol>{t.learn.clickedSteps.map((step, index) => <li key={`clicked-step-${index}`}>{step}</li>)}</ol>
      </section>
      <section className="feature-panel quiz-panel">
        <h2>{t.learn.quizTitle}</h2>
        {questionIndex >= questions.length ? (
          <div className="quiz-complete">
            <h3>{t.learn.quizComplete}</h3>
            <p>{t.learn.quizScore.replace("{{score}}", score).replace("{{total}}", questions.length)}</p>
            <button className="secondary-button" type="button" onClick={restartQuiz}>{t.learn.quizRestart}</button>
          </div>
        ) : (
          <form onSubmit={checkAnswer}>
            <p className="quiz-question">{questionIndex + 1}. {question.prompt}</p>
            <fieldset className="quiz-options" disabled={complete}>
              <legend className="sr-only">{question.prompt}</legend>
              {question.options.map((option, index) => (
                <label key={`${questionIndex}-${index}`}>
                  <input
                    type="radio"
                    name={`quiz-${questionIndex}`}
                    value={index}
                    checked={answer === index}
                    onChange={() => setAnswer(index)}
                  />
                  <span>{option}</span>
                </label>
              ))}
            </fieldset>
            {complete ? (
              <div className="quiz-feedback" role="status">
                <strong>{answer === question.answer ? t.learn.quizCorrect : t.learn.quizIncorrect}</strong>
                <p>{question.explanation}</p>
                <button className="scan-button" type="button" onClick={nextQuestion}>{t.learn.quizNext}</button>
              </div>
            ) : (
              <button className="scan-button" type="submit" disabled={answer === null}>{t.learn.quizSubmit}</button>
            )}
          </form>
        )}
      </section>
    </main>
  );
}
