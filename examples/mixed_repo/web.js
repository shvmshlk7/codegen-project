import { formatName } from "./helpers";

export function renderUser(name) {
  return `<h1>${formatName(name)}</h1>`;
}
