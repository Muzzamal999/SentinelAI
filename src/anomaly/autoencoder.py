"""Small fully-connected autoencoder (Phase 5). Trained on BENIGN-only
traffic so it reconstructs normal flows well and anomalous ones poorly, by
construction — the signal XGBoost's closed-set classifier structurally
can't provide. See docs/system_specification.md section 7."""

import torch
from torch import nn


class Autoencoder(nn.Module):
    def __init__(self, input_dim: int, hidden_dims: list[int]):
        super().__init__()

        encoder_dims = [input_dim] + list(hidden_dims)
        encoder_layers: list[nn.Module] = []
        for i in range(len(encoder_dims) - 1):
            encoder_layers.append(nn.Linear(encoder_dims[i], encoder_dims[i + 1]))
            encoder_layers.append(nn.ReLU())
        self.encoder = nn.Sequential(*encoder_layers)

        decoder_dims = list(reversed(hidden_dims)) + [input_dim]
        decoder_layers: list[nn.Module] = []
        for i in range(len(decoder_dims) - 1):
            decoder_layers.append(nn.Linear(decoder_dims[i], decoder_dims[i + 1]))
            if i < len(decoder_dims) - 2:
                decoder_layers.append(nn.ReLU())
        self.decoder = nn.Sequential(*decoder_layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.decoder(self.encoder(x))
