/** @type {import('next').NextConfig} */
const nextConfig = {
    experimental: {
        serverActions: true,
    },
    async rewrites() {
        return [
            {
                source: '/api/proxy/:path*',
                destination: `${process.env.MINDTRACE_SERVER_URL || 'http://localhost:8000'}/:path*`,
            },
        ];
    },
};

module.exports = nextConfig;
