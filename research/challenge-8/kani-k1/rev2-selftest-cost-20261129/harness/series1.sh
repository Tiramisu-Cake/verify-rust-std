#!/bin/bash
H=/tmp/claude-0/-root/20cbdb53-f9d7-4a48-8922-953f313d300c/scratchpad/h
M=/tmp/claude-0/-root/20cbdb53-f9d7-4a48-8922-953f313d300c/scratchpad/m
R=/root/kani-rev2-gen-stable-selftest-cost-w11
BASE=1b4b1dca26717bab0b175c86c0377c2bbebb9c53 CAND=651e32ae46ac49bd93ff469930403fc35dd7dd3a
"$H/measure.sh" $R $CAND $M/cand1
"$H/measure.sh" $R $BASE $M/base2
"$H/measure.sh" $R $CAND $M/cand2
PROFILE=1 "$H/measure.sh" $R $CAND $M/candprof1
