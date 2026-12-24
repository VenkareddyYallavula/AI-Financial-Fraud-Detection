import torch
from torch import nn


class TimeEncoder(nn.Module):
    def __init__(self, dimension=16):
        super().__init__()
        self.dimension = dimension
        self.linear = nn.Linear(1, dimension)

    def forward(self, delta):
        return torch.sin(self.linear(delta.unsqueeze(-1)))


class TemporalGraphNetwork(nn.Module):
    def __init__(self, edge_features=8, node_features=8, memory_dimension=32, hidden_dimension=32):
        super().__init__()
        self.time_encoder = TimeEncoder(16)
        self.message = nn.Sequential(
            nn.Linear(edge_features + memory_dimension * 2 + 16, hidden_dimension),
            nn.ReLU(),
        )
        self.memory_update = nn.GRUCell(hidden_dimension, memory_dimension)
        self.attention = nn.MultiheadAttention(hidden_dimension + memory_dimension + 16, num_heads=4, batch_first=True)
        self.classifier = nn.Sequential(nn.Linear(hidden_dimension + memory_dimension, 16), nn.ReLU(), nn.Linear(16, 1))
        self.memory_dimension = memory_dimension

    def forward(self, source_memory, destination_memory, edge_features, time_delta):
        time_embedding = self.time_encoder(time_delta)
        message_input = torch.cat([source_memory, destination_memory, edge_features, time_embedding], dim=-1)
        message = self.message(message_input)
        updated_source = self.memory_update(message, source_memory)
        attention_input = torch.cat([message, updated_source, time_embedding], dim=-1).unsqueeze(1)
        attended, _ = self.attention(attention_input, attention_input, attention_input)
        logits = self.classifier(torch.cat([attended.squeeze(1), updated_source], dim=-1))
        return torch.sigmoid(logits).squeeze(-1), updated_source
