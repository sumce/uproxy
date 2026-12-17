// Minimal isolated compiler/runtime smoke, not UProxy production UI.
import { useState } from 'react'
export function App() {
  const [count, setCount] = useState<number>(0)
  return (
    <main>
      <p>B1 React build smoke: {count}</p>
      <button type="button" onClick={() => setCount(previous => previous + 1)}>Test</button>
    </main>
  )
}
