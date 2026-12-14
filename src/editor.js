// Code lab editor: CodeMirror 6, bundled into app.js so it works offline and in the Android app.
import { EditorState, Compartment } from "@codemirror/state";
import {
  EditorView, keymap, lineNumbers, highlightActiveLine, highlightActiveLineGutter, drawSelection,
  dropCursor, rectangularSelection, crosshairCursor, highlightSpecialChars,
} from "@codemirror/view";
import { defaultKeymap, history, historyKeymap, indentWithTab, indentMore, indentLess, toggleComment } from "@codemirror/commands";
import {
  indentOnInput, bracketMatching, foldGutter, foldKeymap, syntaxHighlighting, HighlightStyle, indentUnit,
} from "@codemirror/language";
import {
  autocompletion, completionKeymap, closeBrackets, closeBracketsKeymap, completeFromList, ifNotIn,
} from "@codemirror/autocomplete";
import { searchKeymap, highlightSelectionMatches } from "@codemirror/search";
import { python, pythonLanguage } from "@codemirror/lang-python";
import { javascript, javascriptLanguage, scopeCompletionSource } from "@codemirror/lang-javascript";
import { tags as t } from "@lezer/highlight";

// Colours come from CSS variables, so the editor follows the app's light and dark themes.
const highlight = HighlightStyle.define([
  { tag: [t.keyword, t.controlKeyword, t.moduleKeyword, t.operatorKeyword, t.definitionKeyword, t.modifier], color: "var(--syn-kw)", fontWeight: "600" },
  { tag: [t.string, t.special(t.string), t.regexp], color: "var(--syn-str)" },
  { tag: [t.number, t.bool, t.null, t.atom], color: "var(--syn-num)" },
  { tag: [t.comment, t.lineComment, t.blockComment], color: "var(--syn-com)", fontStyle: "italic" },
  { tag: [t.function(t.variableName), t.function(t.propertyName), t.definition(t.function(t.variableName))], color: "var(--syn-fn)" },
  { tag: [t.className, t.definition(t.className), t.typeName, t.standard(t.variableName)], color: "var(--syn-type)" },
  { tag: [t.propertyName, t.attributeName], color: "var(--syn-prop)" },
  { tag: [t.operator, t.punctuation, t.bracket], color: "var(--syn-op)" },
  { tag: t.self, color: "var(--syn-kw)", fontStyle: "italic" },
  { tag: t.invalid, color: "var(--syn-err)" },
]);

const theme = EditorView.theme({
  "&": { color: "var(--ed-fg)", backgroundColor: "var(--ed-bg)", fontSize: "14px", height: "100%" },
  ".cm-scroller": { fontFamily: "var(--mono)", lineHeight: "1.6", overflow: "auto" },
  ".cm-content": { caretColor: "var(--pri)", padding: "12px 0" },
  ".cm-cursor, .cm-dropCursor": { borderLeftColor: "var(--pri)", borderLeftWidth: "2px" },
  "&.cm-focused .cm-selectionBackground, .cm-selectionBackground, .cm-content ::selection": { backgroundColor: "var(--ed-sel)" },
  ".cm-gutters": { backgroundColor: "var(--ed-gutter)", color: "var(--ed-ln)", border: "none", borderRight: "1px solid var(--line)" },
  ".cm-activeLine": { backgroundColor: "var(--ed-active)" },
  ".cm-activeLineGutter": { backgroundColor: "var(--ed-active)", color: "var(--ed-fg)" },
  "&.cm-focused .cm-matchingBracket": { backgroundColor: "var(--ed-match)", outline: "1px solid var(--pri)" },
  "&.cm-focused .cm-nonmatchingBracket": { backgroundColor: "transparent", outline: "1px solid var(--syn-err)" },
  ".cm-selectionMatch": { backgroundColor: "var(--ed-match)" },
  ".cm-foldPlaceholder": { backgroundColor: "var(--soft)", border: "none", color: "var(--muted)" },
  ".cm-tooltip": { backgroundColor: "var(--card)", border: "1px solid var(--line)", borderRadius: "12px", overflow: "hidden", boxShadow: "0 12px 32px rgba(0,0,0,.25)" },
  ".cm-tooltip-autocomplete > ul": { fontFamily: "var(--mono)", fontSize: "13px", maxHeight: "14em" },
  ".cm-tooltip-autocomplete > ul > li": { padding: "4px 10px" },
  ".cm-tooltip-autocomplete > ul > li[aria-selected]": { backgroundColor: "var(--pri)", color: "#fff" },
  ".cm-completionDetail": { color: "var(--muted)", fontStyle: "normal", marginLeft: "8px" },
  ".cm-panels": { backgroundColor: "var(--card)", color: "var(--ink)", borderTop: "1px solid var(--line)" },
  ".cm-panels input, .cm-panels button": { font: "inherit", fontSize: "13px" },
});

const PY_WORDS = [
  ..."False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield".split(" ").map((w) => ({ label: w, type: "keyword" })),
  ..."print len range enumerate zip map filter sorted reversed sum min max abs round int float str bool list dict set tuple type isinstance input open super any all".split(" ").map((w) => ({ label: w, type: "function", detail: "built-in" })),
  ...[["numpy", "import numpy as np"], ["pandas", "import pandas as pd"], ["matplotlib", "import matplotlib.pyplot as plt"], ["sklearn", "from sklearn"]].map(([label, detail]) => ({ label, type: "namespace", detail })),
  ..."np.array np.zeros np.ones np.arange np.linspace np.dot np.mean np.std np.random pd.DataFrame pd.Series pd.read_csv plt.plot plt.scatter plt.show plt.title plt.xlabel plt.ylabel".split(" ").map((w) => ({ label: w, type: "function" })),
];
const pyExtra = pythonLanguage.data.of({ autocomplete: ifNotIn(["String", "Comment"], completeFromList(PY_WORDS)) });
const jsExtra = javascriptLanguage.data.of({ autocomplete: scopeCompletionSource(globalThis) });
const langFor = (lang) => (lang === "python" ? [python(), pyExtra] : [javascript(), jsExtra]);

const language = new Compartment();

// Makes an editor inside `parent`. onChange gets the whole text after every edit; onRun is Ctrl/Cmd+Enter.
export function createEditor(parent, { doc = "", lang = "python", onChange, onRun, label = "Code" } = {}) {
  const runKeys = [{ key: "Mod-Enter", preventDefault: true, run: () => { onRun?.(); return true; } }, { key: "Shift-Enter", preventDefault: true, run: () => { onRun?.(); return true; } }];
  const view = new EditorView({
    parent,
    state: EditorState.create({
      doc,
      extensions: [
        lineNumbers(), highlightActiveLineGutter(), highlightSpecialChars(), history(), foldGutter(), drawSelection(), dropCursor(),
        EditorState.allowMultipleSelections.of(true), indentOnInput(), indentUnit.of("    "), EditorState.tabSize.of(4),
        syntaxHighlighting(highlight), bracketMatching(), closeBrackets(), autocompletion({ activateOnTyping: true, icons: false }),
        rectangularSelection(), crosshairCursor(), highlightActiveLine(), highlightSelectionMatches(),
        keymap.of([...runKeys, ...closeBracketsKeymap, ...defaultKeymap, ...searchKeymap, ...historyKeymap, ...foldKeymap, ...completionKeymap, indentWithTab, { key: "Mod-/", run: toggleComment }]),
        language.of(langFor(lang)), theme,
        EditorView.contentAttributes.of({ "aria-label": label, autocapitalize: "off", autocorrect: "off", spellcheck: "false", translate: "no" }),
        EditorView.updateListener.of((u) => { if (u.docChanged) onChange?.(u.state.doc.toString()); }),
      ],
    }),
  });
  return view;
}

export function setEditorText(view, text) {
  view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: text } });
}
export function editorIndent(view, dir) {
  view.focus();
  return (dir === "out" ? indentLess : indentMore)(view);
}
// Types text at the cursor (used by the symbol keys above the editor on phones).
export function editorInsert(view, text) {
  view.focus();
  const { from, to } = view.state.selection.main;
  view.dispatch(view.state.update({ changes: { from, to, insert: text }, selection: { anchor: from + text.length }, userEvent: "input.type", scrollIntoView: true }));
}
