import torch
from torch import nn


class TransactionTransformer(nn.Module):
    def __init__(self, feature_dimension=6, hidden_dimension=32, sequence_length=20):
        super().__init__()
        self.input_projection = nn.Linear(feature_dimension, hidden_dimension)
        encoder_layer = nn.TransformerEncoderLayer(hidden_dimension, nhead=4, batch_first=True)
        self.encoder = nn.TransformerEncoder(encoder_layer, num_layers=2)
        self.classifier = nn.Sequential(nn.Linear(hidden_dimension, 16), nn.ReLU(), nn.Linear(16, 1))

    def forward(self, sequences):
        encoded = self.encoder(self.input_projection(sequences))
        pooled = encoded.mean(dim=1)
        return torch.sigmoid(self.classifier(pooled)).squeeze(-1)
