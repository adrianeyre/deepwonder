import { Component, type ReactNode } from 'react';

/** A part that breaks, for example because there is no 3D graphics, must never take the rest of the game with it. */
export class Safe extends Component<{ children: ReactNode; instead: ReactNode }, { bad: boolean }> {
  state = { bad: false };
  static getDerivedStateFromError() {
    return { bad: true };
  }
  render() {
    return this.state.bad ? this.props.instead : this.props.children;
  }
}
