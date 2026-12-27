import {defineConfig} from "@playwright/test";
export default defineConfig({
  testDir:"./browser-tests",
  use:{baseURL:"http://localhost:8000",channel:"msedge",headless:true},
  workers:1,
  timeout:45000,
});
