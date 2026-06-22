// Copyright 2026 The Fuchsia Authors. All rights reserved.
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#[derive(Debug, thiserror::Error)]
pub enum SmokeError {
    #[error("modern third-party crate alias smoke")]
    Alias,
}

#[async_trait::async_trait]
pub trait SmokeTrait {
    async fn run(&self) -> anyhow::Result<()>;
}

pub fn ready_ok() -> futures::future::Ready<anyhow::Result<()>> {
    futures::future::ready(Ok(()))
}
