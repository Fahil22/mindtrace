'use client';

import Link from 'next/link';

export function Header() {
    return (
        <header className="border-b border-border bg-card/50 backdrop-blur-sm sticky top-0 z-50">
            <div className="container mx-auto px-4 h-14 flex items-center justify-between">
                {/* Logo */}
                <Link href="/" className="flex items-center gap-2 group">
                    <div className="relative">
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-purple-500 via-blue-500 to-cyan-500 flex items-center justify-center">
                            <span className="text-white font-bold text-sm">M</span>
                        </div>
                        <div className="absolute inset-0 rounded-lg bg-gradient-to-br from-purple-500 via-blue-500 to-cyan-500 opacity-0 group-hover:opacity-50 blur-lg transition-opacity" />
                    </div>
                    <span className="font-semibold text-lg">
                        Mind<span className="text-primary">Trace</span>
                    </span>
                </Link>

                {/* Navigation */}
                <nav className="flex items-center gap-6">
                    <Link
                        href="/"
                        className="text-sm text-muted-foreground hover:text-foreground transition-colors"
                    >
                        Traces
                    </Link>
                    <Link
                        href="/agents"
                        className="text-sm text-muted-foreground hover:text-foreground transition-colors"
                    >
                        Agents
                    </Link>
                    <Link
                        href="/settings"
                        className="text-sm text-muted-foreground hover:text-foreground transition-colors"
                    >
                        Settings
                    </Link>
                </nav>

                {/* Status */}
                <div className="flex items-center gap-3">
                    <div className="flex items-center gap-2">
                        <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
                        <span className="text-xs text-muted-foreground">Connected</span>
                    </div>
                </div>
            </div>
        </header>
    );
}
