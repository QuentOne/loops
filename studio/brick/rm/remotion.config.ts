import {Config} from '@remotion/cli/config';if(process.env.CHROME_HEADLESS)Config.setBrowserExecutable(process.env.CHROME_HEADLESS);Config.setVideoImageFormat('jpeg');Config.setJpegQuality(95);
