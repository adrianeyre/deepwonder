/** The Submarine's paint, from the locker. */
export const paintOf = (name = 'yellow') =>
  ({ yellow: '#e8b52e', white: '#f1f1ea', orangered: '#e2552b', teal: '#16868c', purple: '#7a4aa0' })[name] ??
  '#e8b52e';
