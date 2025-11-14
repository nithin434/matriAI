"use client"

import { Users, Filter } from "lucide-react"

interface Match {
  _id: string
  Age: number
  Gender: string
  State?: string
}

interface CandidatesListProps {
  candidates: Match[]
}

export default function CandidatesList({ candidates }: CandidatesListProps) {
  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="sticky top-0 z-10 p-3 sm:p-4 border-b border-border bg-card/80 backdrop-blur-sm">
        <div className="flex items-center justify-between mb-2 sm:mb-3">
          <h3 className="text-sm sm:text-base font-semibold flex items-center gap-2">
            <Users className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-accent" />
            Candidates
          </h3>
          <span className="text-xs bg-accent/10 text-accent px-2 py-1 rounded-full font-medium">
            {candidates.length}
          </span>
        </div>
        <button className="w-full flex items-center justify-center gap-2 px-3 py-1.5 sm:py-2 rounded-lg bg-muted/30 hover:bg-muted/50 text-xs sm:text-sm text-foreground/80 transition-smooth border border-border/50">
          <Filter className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
          Quick Filters
        </button>
      </div>

      {/* Candidates List */}
      <div className="flex-1 overflow-y-auto space-y-2 p-3 sm:p-4">
        {candidates.map((candidate, idx) => (
          <div
            key={candidate._id}
            className="group p-2.5 sm:p-3 rounded-lg border border-border/50 bg-card/30 hover:bg-card/60 hover:border-accent/30 transition-smooth cursor-pointer"
          >
            <div className="flex items-start justify-between mb-1.5 sm:mb-2">
              <div>
                <p className="text-xs sm:text-sm font-medium text-foreground">#{idx + 1}</p>
                <p className="text-xs text-muted-foreground mt-0.5 break-all">ID: {candidate._id.slice(0, 6)}</p>
              </div>
              <span className="text-xs bg-accent/10 text-accent px-1.5 sm:px-2 py-0.5 sm:py-1 rounded font-medium flex-shrink-0">{candidate.Age}</span>
            </div>
            <div className="space-y-0.5 sm:space-y-1 text-xs text-foreground/70">
              <p>{candidate.Gender}</p>
              {candidate.State && <p className="truncate">{candidate.State}</p>}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
