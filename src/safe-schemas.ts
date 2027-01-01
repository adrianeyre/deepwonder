import { z } from 'zod';

// Zod normally builds code from text to go faster. The page's security policy forbids that, so ask it not to try.
z.config({ jitless: true });
