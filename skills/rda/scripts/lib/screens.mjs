// Reads the screen inventory (.rda/screens.md): one screen per line, starting with its route.

/**
 * Returns { routes, manual }. A line counts as a route only when it starts with one, after any
 * bullet, number, checkbox or backtick, so routes mentioned in passing are left alone. `manual` holds
 * the list items a URL alone can't reach: dialogs, states, logos, and routes with a placeholder (/courses/:id).
 */
export function readScreens(text) {
  const routes = [], manual = [];
  for (const line of text.split(/\r?\n/)) {
    const item = line.match(/^\s*(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?(.+)$/);
    const body = (item ? item[1] : line).trim();
    const route = body.match(/^[`<]?((?:https?:\/\/|\/)[^\s`>|,]*)/)?.[1];
    if (route && !/\/:|[[{*]/.test(route)) { if (!routes.includes(route)) routes.push(route); }
    else if (route || item) manual.push(body);
  }
  return { routes, manual };
}
