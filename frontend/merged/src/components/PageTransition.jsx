import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';

const variants = {
    enter: (direction) => ({
        x: direction > 0 ? 30 : -30,
        opacity: 0,
    }),
    center: {
        zIndex: 1,
        x: 0,
        opacity: 1,
    },
    exit: (direction) => ({
        zIndex: 0,
        x: direction < 0 ? 30 : -30,
        opacity: 0,
    }),
};

const MotionDiv = motion.div;

const PageTransition = ({ children, pageKey, direction }) => {
    return (
        <div className="overflow-hidden relative min-h-[400px] w-full">
            <AnimatePresence mode="popLayout" custom={direction}>
                <MotionDiv
                    key={pageKey}
                    custom={direction}
                    variants={variants}
                    initial="enter"
                    animate="center"
                    exit="exit"
                    transition={{
                        x: { type: "spring", stiffness: 200, damping: 40 },
                        opacity: { duration: 0.2 }
                    }}
                    className="w-full"
                >
                    {children}
                </MotionDiv>
            </AnimatePresence>
        </div>
    );
};

export default PageTransition;
