import { test, expect } from "vitest";
import { project } from "./layout";
test("left monitor", () =>
  expect(
    project({
      screens: [
        [-100, 0, 0, 100],
        [0, 0, 100, 100],
      ],
      rect: [-100, 0, 0, 100],
    }),
  ).toEqual({ left: "0%", top: "0%", width: "50%", height: "100%" }));
