/* Adapted from meszmate/gist, components/lesson/step-renderers/multiple-choice-renderer.tsx
 * commit d31b0b292cc25407eba40c4deee4e49a10928c56. Copyright (c) 2025 Matthew Meszaros (MIT).
 * See public/licenses/gist-MIT.txt. Changes: server-feedback props, native CSS, accessible selection;
 * no answer keys until the backend records an answer. No imported artwork/audio.
 */
export function MultipleChoice({ prompt, options, selected, correctIndex, checked, disabled, onAnswer }: {
  prompt: string; options: string[]; selected: number | null; correctIndex?: number;
  checked: boolean; disabled: boolean; onAnswer: (index: number) => void;
}) {
  const isCorrect = selected === correctIndex;
  return <div className="practice-options" role="group" aria-label="Answer choices">
    <h2 className="practice-prompt">{prompt}</h2>
    {options.map((text, index) => {
      const isSelected = selected === index;
      const isCorrectOption = checked && correctIndex === index;
      const isWrong = checked && isSelected && !isCorrect;
      return <button type="button" key={index} onClick={() => !disabled && onAnswer(index)}
        disabled={disabled} aria-pressed={isSelected}
        className={["practice-option", !checked && isSelected ? "selected" : "", isCorrectOption ? "correct" : "", isWrong ? "incorrect" : ""].join(" ")}>
        <span className="practice-letter" aria-hidden="true">{isCorrectOption ? "✓" : isWrong ? "×" : String.fromCharCode(65 + index)}</span>
        <span>{text}</span>{isCorrectOption && <span className="sr-only">Correct answer</span>}
      </button>;
    })}
  </div>;
}
