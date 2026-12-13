// Command collector receives security and business events over HTTP and exposes Prometheus metrics.
package main

import (
	"context"
	"log/slog"
	"net"
	"os"
	"os/signal"
	"syscall"

	"github.com/mohamedazizsebihi/isoset-finale-project-/apps/collector-go/internal/server"
)

const defaultAddr = ":8081"

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	if err := run(logger); err != nil {
		logger.Error("collector failed", "error", err.Error())
		os.Exit(1)
	}
}

func run(logger *slog.Logger) error {
	addr := os.Getenv("COLLECTOR_ADDR")
	if addr == "" {
		addr = defaultAddr
	}

	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	ln, err := (&net.ListenConfig{}).Listen(ctx, "tcp", addr)
	if err != nil {
		return err
	}
	srv := server.NewHTTPServer(addr, server.New(logger).Handler())
	return server.Run(ctx, ln, srv, logger, server.ShutdownTimeout)
}
