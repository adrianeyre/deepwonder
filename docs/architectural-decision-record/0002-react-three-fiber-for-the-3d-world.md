# React Three Fiber for the 3D world

The game uses TypeScript, React and Vite, with three.js drawn through React Three Fiber. The interface is as large as the 3D world (Logbook, Quizzes, Boat activities), and this lets both share one language and one component model. Twistopia already uses the same stack.

## Considered options

- **Babylon.js**: more is built in, but it fits React less closely and nothing could be reused.
- **Unity or Godot exported to the web**: stronger editing tools, but large first downloads, weaker tablet support and accessible menus that are much harder to build.

## Consequences

- Creature behaviour is plain TypeScript, kept apart from React and the renderer so that it can be tested without a screen.
- Values that change every frame never pass through React state.
- Water, caustics and light beams have to be built or adapted, not switched on.
