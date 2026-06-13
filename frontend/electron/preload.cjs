const { contextBridge } = require("electron");

contextBridge.exposeInMainWorld("examPilot", {
  platform: process.platform
});
