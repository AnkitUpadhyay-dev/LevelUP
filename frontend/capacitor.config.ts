import { CapacitorConfig } from "@capacitor/cli";

const config: CapacitorConfig = {
  appId: "com.levelup.app",
  appName: "LevelUP",
  webDir: "dist",
  // When running on a real device, point to your deployed backend.
  // During dev with `npx cap run android --livereload`, the server block is used.
  server: {
    // androidScheme tells Capacitor to use HTTPS on Android (avoids mixed-content issues)
    androidScheme: "https",
    // For live reload during development:
    // url: "http://YOUR_LOCAL_IP:5173",
    // cleartext: true,
  },
  android: {
    // Allow HTTP cleartext traffic to localhost during dev
    allowMixedContent: true,
  },
  plugins: {
    SplashScreen: {
      launchShowDuration: 0,
      backgroundColor: "#070B14",
      showSpinner: false,
    },
  },
};

export default config;