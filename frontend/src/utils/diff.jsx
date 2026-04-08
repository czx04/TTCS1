import { diffWordsWithSpace } from 'diff';

function normalize(text) {
  return text
    .replace(/[.,]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

export function getDiffParts(textA, textB) {
  if (!textA && !textB) return [];

  if (!textA) {
    return [{ value: textB, added: true }];
  }

  if (!textB) {
    return [{ value: textA, removed: true }];
  }

  return diffWordsWithSpace(normalize(textA), normalize(textB));
}