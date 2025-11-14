"use client"

import { Heart, MapPin, Calendar, Users } from "lucide-react"

interface Match {
  _id: string
  Age: number
  Gender: string
  Caste?: string
  Sect?: string
  State?: string
  Marital_Status?: string
  content?: string
}

interface MatchCardProps {
  match: Match
  rank: number
  isTop?: boolean
}

export default function MatchCard({ match, rank, isTop }: MatchCardProps) {
  return (
    <div
      className={`group relative rounded-lg border transition-smooth overflow-hidden ${
        isTop
          ? "border-accent/50 bg-card shadow-lg shadow-accent/10 hover:shadow-xl hover:shadow-accent/20"
          : "border-border bg-card/50 hover:bg-card hover:border-accent/30"
      }`}
    >
      {/* Rank Badge */}
      <div className="absolute top-2 sm:top-3 right-2 sm:right-3 z-10">
        <div
          className={`px-2 sm:px-3 py-1 rounded-full text-xs font-semibold transition-smooth ${
            isTop
              ? "bg-accent/20 text-accent border border-accent/30"
              : "bg-muted/50 text-muted-foreground border border-border"
          }`}
        >
          #{rank} Match
        </div>
      </div>

      {/* Content */}
      <div className="p-4 sm:p-5 space-y-3 sm:space-y-4">
        {/* Header */}
        <div className="flex items-start justify-between pr-16 sm:pr-20">
          <div>
            <h3 className="text-base sm:text-lg font-semibold text-foreground">User {match._id.slice(0, 8)}</h3>
            <p className="text-xs sm:text-sm text-muted-foreground mt-0.5 sm:mt-1 break-all">ID: {match._id}</p>
          </div>
          <Heart
            className={`w-4 h-4 sm:w-5 sm:h-5 transition-smooth flex-shrink-0 ${
              isTop ? "text-accent fill-accent" : "text-muted-foreground hover:text-accent"
            }`}
          />
        </div>

        {/* Details Grid */}
        <div className="grid grid-cols-2 gap-2 sm:gap-3">
          <div className="flex items-center gap-1.5 sm:gap-2 text-xs sm:text-sm">
            <Calendar className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-accent/60 flex-shrink-0" />
            <span className="text-foreground/80">{match.Age} years</span>
          </div>
          <div className="flex items-center gap-1.5 sm:gap-2 text-xs sm:text-sm">
            <Users className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-accent/60 flex-shrink-0" />
            <span className="text-foreground/80">{match.Gender}</span>
          </div>
          {match.State && (
            <div className="flex items-center gap-1.5 sm:gap-2 text-xs sm:text-sm col-span-2">
              <MapPin className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-accent/60 flex-shrink-0" />
              <span className="text-foreground/80">{match.State}</span>
            </div>
          )}
        </div>

        {/* Details */}
        <div className="space-y-1.5 sm:space-y-2 pt-2 border-t border-border/50">
          {match.Caste && (
            <div className="flex justify-between text-xs sm:text-sm gap-2">
              <span className="text-muted-foreground flex-shrink-0">Caste:</span>
              <span className="text-foreground/80 font-medium text-right break-words">{match.Caste}</span>
            </div>
          )}
          {match.Sect && (
            <div className="flex justify-between text-xs sm:text-sm gap-2">
              <span className="text-muted-foreground flex-shrink-0">Sect:</span>
              <span className="text-foreground/80 font-medium text-right break-words">{match.Sect}</span>
            </div>
          )}
          {match.Marital_Status && (
            <div className="flex justify-between text-xs sm:text-sm gap-2">
              <span className="text-muted-foreground flex-shrink-0">Status:</span>
              <span className="text-foreground/80 font-medium text-right break-words">{match.Marital_Status}</span>
            </div>
          )}
        </div>

        {/* Content Snippet */}
        {match.content && (
          <div className="p-2.5 sm:p-3 rounded-lg bg-muted/20 border border-border/50">
            <p className="text-xs text-muted-foreground line-clamp-2">{match.content}</p>
          </div>
        )}

        {/* View Profile Button */}
        <button className="w-full py-2 px-3 rounded-lg bg-accent/10 hover:bg-accent/20 text-accent font-medium text-xs sm:text-sm transition-smooth border border-accent/20 hover:border-accent/40">
          View Profile
        </button>
      </div>
    </div>
  )
}
