import React from 'react';import {Composition} from 'remotion';import {Film} from './Film';import edit from './edit.json';
export const Root:React.FC=()=><Composition id="Film" component={Film} width={1080} height={1920} fps={edit.fps} durationInFrames={edit.N}/>;
