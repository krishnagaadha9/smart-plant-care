import { Component } from 'react'

/** Without this, one fault in the app would leave a blank page. */
export default class ErrorPage extends Component {
  state = { problem: null }

  static getDerivedStateFromError(problem) {
    return { problem }
  }

  render() {
    const { problem } = this.state
    if (!problem) return this.props.children
    return (
      <main role="alert" className="mx-auto max-w-md px-4 pt-8">
        <h1 className="font-display text-2xl font-semibold text-forest">The app stopped working on this page</h1>
        <p className="mt-3">Your saved records are not affected. Reload the page to continue.</p>
        <p className="mt-3 text-sm text-moss">Reason: {String(problem.message || problem)}</p>
        <button className="button-main mt-5" onClick={() => window.location.reload()}>
          Reload
        </button>
      </main>
    )
  }
}
