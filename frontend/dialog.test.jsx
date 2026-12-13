import { expect, test } from "vitest";
import { readFileSync } from "node:fs";

test("the global reset preserves viewport centering for native dialogs", () => {
  // jsdom can check the cascade. Actual geometry requires a browser.
  const style = document.createElement("style");
  style.textContent = readFileSync("style.css", "utf8").replace(/^@import .*;$/gm, "");
  const dialog = document.createElement("dialog");
  dialog.open = true;
  document.head.append(style);
  document.body.append(dialog);
  try {
    const layout = getComputedStyle(dialog);
    expect(layout.margin).toBe("auto");
    expect(layout.position).toBe("fixed");
    expect(layout.inset).toBe("0");
    expect(layout.overflowY).toBe("auto");
  } finally {
    dialog.remove();
    style.remove();
  }
});
